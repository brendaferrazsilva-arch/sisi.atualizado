import sqlite3
from datetime import datetime
import hashlib
import os

# ==================== CONEXÃO COM O BANCO ====================
def conectar():
    conn = sqlite3.connect('sisvendas.db')
    conn.row_factory = sqlite3.Row
    return conn

# ==================== CRIAÇÃO DAS TABELAS ====================
def criar_tabelas():
    conn = conectar()
    cursor = conn.cursor()

    # Clientes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT UNIQUE,
            telefone TEXT,
            email TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL
        )
    ''')

    # Produtos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL,
            estoque INTEGER NOT NULL DEFAULT 0
        )
    ''')

    # Vendas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER,
            data TEXT NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        )
    ''')

    # Itens da Venda
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS itens_venda (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venda_id INTEGER,
            produto_id INTEGER,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            FOREIGN KEY (venda_id) REFERENCES vendas(id),
            FOREIGN KEY (produto_id) REFERENCES produtos(id)
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ Banco de dados criado/atualizado com sucesso!\n")

# ==================== HASH DE SENHA ====================
def hash_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()

# ==================== CADASTROS ====================
def cadastrar_cliente():
    print("\n--- Cadastro de Cliente ---")
    nome = input("Nome completo: ").strip()
    cpf = input("CPF (opcional): ").strip()
    telefone = input("Telefone: ").strip()
    email = input("Email: ").strip()
    senha = input("Senha: ").strip()

    if not nome or not email or not senha:
        print("❌ Nome, email e senha são obrigatórios!")
        return

    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO clientes (nome, cpf, telefone, email, senha)
            VALUES (?, ?, ?, ?, ?)
        """, (nome, cpf, telefone, email, hash_senha(senha)))
        conn.commit()
        print("✅ Cliente cadastrado com sucesso!")
    except sqlite3.IntegrityError:
        print("❌ Erro: CPF ou Email já cadastrado!")
    finally:
        conn.close()

def cadastrar_produto():
    print("\n--- Cadastro de Produto ---")
    nome = input("Nome do produto: ").strip()
    preco = float(input("Preço (R$): "))
    estoque = int(input("Estoque inicial: "))

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO produtos (nome, preco, estoque) VALUES (?, ?, ?)",
                   (nome, preco, estoque))
    conn.commit()
    conn.close()
    print("✅ Produto cadastrado com sucesso!")

# ==================== LOGIN ====================
def login_cliente():
    print("\n--- Login do Cliente ---")
    email = input("Email: ").strip()
    senha = input("Senha: ").strip()

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome FROM clientes WHERE email = ? AND senha = ?",
                   (email, hash_senha(senha)))
    cliente = cursor.fetchone()
    conn.close()

    if cliente:
        print(f"\n✅ Login realizado! Bem-vindo(a), {cliente['nome']}")
        return cliente['id']
    else:
        print("❌ Email ou senha incorretos!")
        return None

# ==================== REALIZAR COMPRA ====================
def realizar_venda(cliente_id):
    conn = conectar()
    cursor = conn.cursor()

    data = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO vendas (cliente_id, data, total) VALUES (?, ?, 0)", 
                   (cliente_id, data))
    venda_id = cursor.lastrowid
    total_venda = 0.0

    print("\n--- Nova Compra ---")

    while True:
        cursor.execute("SELECT id, nome, preco, estoque FROM produtos WHERE estoque > 0")
        produtos = cursor.fetchall()

        if not produtos:
            print("Não há produtos em estoque!")
            break

        print("\nProdutos disponíveis:")
        for p in produtos:
            print(f"{p['id']:3d} | {p['nome']:<25} | R$ {p['preco']:8.2f} | Estoque: {p['estoque']}")

        try:
            prod_id = int(input("\nID do produto (0 para finalizar): "))
            if prod_id == 0:
                break
            quantidade = int(input("Quantidade: "))

            cursor.execute("SELECT preco, estoque FROM produtos WHERE id = ?", (prod_id,))
            produto = cursor.fetchone()

            if not produto or quantidade <= 0 or quantidade > produto['estoque']:
                print("❌ Quantidade inválida ou estoque insuficiente!")
                continue

            subtotal = quantidade * produto['preco']
            total_venda += subtotal

            cursor.execute("""
                INSERT INTO itens_venda (venda_id, produto_id, quantidade, preco_unitario)
                VALUES (?, ?, ?, ?)
            """, (venda_id, prod_id, quantidade, produto['preco']))

            cursor.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", 
                           (quantidade, prod_id))

            print(f"✅ Item adicionado! Subtotal: R$ {subtotal:.2f}")
        except ValueError:
            print("❌ Entrada inválida!")

    cursor.execute("UPDATE vendas SET total = ? WHERE id = ?", (total_venda, venda_id))
    conn.commit()
    conn.close()

    print(f"\n✅ Compra finalizada com sucesso! Total: R$ {total_venda:.2f}")

# ==================== MINHAS COMPRAS ====================
def ver_minhas_compras(cliente_id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT v.id, v.data, v.total 
        FROM vendas v 
        WHERE v.cliente_id = ? 
        ORDER BY v.data DESC
    """, (cliente_id,))
    compras = cursor.fetchall()
    conn.close()

    print("\n" + "="*50)
    print("MINHAS COMPRAS")
    print("="*50)
    if not compras:
        print("Você ainda não possui compras.")
        return

    for c in compras:
        print(f"ID: {c['id']} | Data: {c['data']} | Total: R$ {c['total']:.2f}")

# ==================== LISTAGENS (Admin) ====================
def listar_clientes():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, cpf, email, telefone FROM clientes")
    clientes = cursor.fetchall()
    conn.close()

    print("\n=== LISTA DE CLIENTES ===")
    for c in clientes:
        print(f"ID: {c['id']} | {c['nome']} | CPF: {c['cpf']} | Email: {c['email']}")

def listar_produtos():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM produtos ORDER BY nome")
    produtos = cursor.fetchall()
    conn.close()

    print("\n=== LISTA DE PRODUTOS ===")
    for p in produtos:
        print(f"ID: {p['id']:3d} | {p['nome']:<25} | R$ {p['preco']:.2f} | Estoque: {p['estoque']}")

def listar_vendas():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT v.id, c.nome as cliente, v.data, v.total 
        FROM vendas v 
        LEFT JOIN clientes c ON v.cliente_id = c.id 
        ORDER BY v.id DESC
    """)
    vendas = cursor.fetchall()
    conn.close()

    print("\n=== HISTÓRICO DE VENDAS ===")
    for v in vendas:
        print(f"ID: {v['id']} | Cliente: {v['cliente']} | Data: {v['data']} | Total: R$ {v['total']:.2f}")

# ==================== MENU PRINCIPAL ====================
def menu():
    criar_tabelas()
    
    while True:
        print("\n" + "="*55)
        print("               SISTEMA DE VENDAS")
        print("="*55)
        print("1. Cadastrar Cliente")
        print("2. Cadastrar Produto")
        print("3. Login Cliente")
        print("4. Realizar Venda (Modo Admin)")
        print("5. Listar Clientes")
        print("6. Listar Produtos")
        print("7. Listar Todas as Vendas")
        print("0. Sair")
        print("="*55)

        opcao = input("\nEscolha uma opção: ").strip()

        if opcao == '1':
            cadastrar_cliente()
        elif opcao == '2':
            cadastrar_produto()
        elif opcao == '3':
            cliente_id = login_cliente()
            if cliente_id:
                while True:
                    print("\n--- Menu Cliente ---")
                    print("1. Ver Produtos")
                    print("2. Fazer Compra")
                    print("3. Ver Minhas Compras")
                    print("0. Sair da Conta")
                    sub = input("Opção: ")
                    if sub == '1':
                        listar_produtos()
                    elif sub == '2':
                        realizar_venda(cliente_id)
                    elif sub == '3':
                        ver_minhas_compras(cliente_id)
                    elif sub == '0':
                        break
        elif opcao == '4':
            realizar_venda(None)  # Modo Admin
        elif opcao == '5':
            listar_clientes()
        elif opcao == '6':
            listar_produtos()
        elif opcao == '7':
            listar_vendas()
        elif opcao == '0':
            print("👋 Saindo do sistema... Até logo!")
            break
        else:
            print("Opção inválida!")

if __name__ == "__main__":
    menu()