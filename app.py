from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost:3306/db_prudencios'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'gghdjd765dgd667djdhd009dqdDFGHJ233'
db = SQLAlchemy(app)

# --- Configuração do Admin ---
ADMIN_EMAIL = 'elainegprudencio@gmail.com' 

# Modelos
class Cliente(db.Model):
    __tablename__ = 'clientes'
    id_cliente = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    senha_hash = db.Column(db.String(255), nullable=True) 
    telefone = db.Column(db.String(20))
    endereco = db.Column(db.String(255))
    cep = db.Column(db.String(8))
    data_nascimento = db.Column(db.Date)
    data_cadastro = db.Column(db.DateTime, default=datetime.now)

    vendas = db.relationship('Venda', backref='cliente', lazy=True)

    def __repr__(self):
        return f"<Cliente {self.nome}>"

    def set_password(self, password):
        self.senha_hash = generate_password_hash(password)

    def check_password(self, password):
        if self.senha_hash is None:
            return False
        return check_password_hash(self.senha_hash, password)

class Produto(db.Model):
    __tablename__ = 'produtos'
    id_produto = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome_produto = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text)
    preco = db.Column(db.Numeric(10, 2), nullable=False)
    estoque = db.Column(db.Integer, nullable=False, default=0)
    data_adicao = db.Column(db.DateTime, default=datetime.now)
    imagem_url = db.Column(db.String(255), nullable=True)
    itens_venda = db.relationship('ItemVenda', backref='produto', lazy=True)

    def __repr__(self):
        return f"<Produto {self.nome_produto}>"
    
class Venda(db.Model):
    __tablename__ = 'vendas'
    id_venda = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_cliente = db.Column(db.Integer, db.ForeignKey('clientes.id_cliente'), nullable=False)
    data_venda = db.Column(db.DateTime, default=datetime.now)
    valor_total = db.Column(db.Numeric(10, 2), nullable=False)
    status_venda = db.Column(db.String(50), default='Pendente de Confirmação')
    endereco_entrega = db.Column(db.String(255))
    metodo_entrega = db.Column(db.String(100))
    valor_frete = db.Column(db.Numeric(10, 2), default=0.00)
    itens_venda = db.relationship('ItemVenda', backref='venda', lazy=True)
    historico_status = db.relationship('HistoricoStatusVenda', backref='venda', lazy=True)

    def __repr__(self):
        return f"<Venda {self.id_venda} - Cliente: {self.id_cliente}>"
    
class ItemVenda(db.Model):
    __tablename__ = 'itens_venda'
    id_item_venda = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_venda = db.Column(db.Integer, db.ForeignKey('vendas.id_venda'), nullable=False)
    id_produto = db.Column(db.Integer, db.ForeignKey('produtos.id_produto'), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    preco_unitario = db.Column(db.Numeric(10, 2), nullable=False)

    def __repr__(self):
        return f"<ItemVenda {self.id_item_venda} - Venda: {self.id_venda} - Produto: {self.id_produto}>"
    
class HistoricoStatusVenda(db.Model):
    __tablename__ = 'historico_status_venda'
    id_historico = db.Column(db.Integer, primary_key=True)
    id_venda = db.Column(db.Integer, db.ForeignKey('vendas.id_venda'), nullable=False)
    status_anterior = db.Column(db.String(50))
    novo_status = db.Column(db.String(50), nullable=False)
    data_mudanca = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f"<Historico Status Venda {self.id_historico} - Venda: {self.id_venda} - Novo Status: {self.novo_status}>"
    
# --- Funções auxiliares de autenticação ---
def get_current_logged_in_cliente():
    client_id = session.get('client_id')
    if client_id:
        return Cliente.query.get(int(client_id))
    return None

def is_admin(cliente):
    return cliente and cliente.email == ADMIN_EMAIL

def login_required_custom(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'client_id' not in session:
            flash('Por favor, faça login para acessar esta página.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required_custom(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        current_client = get_current_logged_in_cliente()
        if not current_client or not is_admin(current_client):
            flash('Acesso negado. Você não tem permissão de administrador.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Rotas ---

@app.route('/')
def index():
    current_logged_in_cliente = get_current_logged_in_cliente()
    return render_template('index.html', 
                           current_client=current_logged_in_cliente, 
                           is_admin=is_admin(current_logged_in_cliente))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'client_id' in session:
        flash('Você já está logado. Faça logout para criar uma nova conta.', 'info')
        return redirect(url_for('client_profile')) 

    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        telefone = request.form.get('telefone')
        nascimento_str = request.form.get('nascimento') # Obtenha como string

        if not nome or not email or not senha:
            flash('Nome, Email e Senha são campos obrigatórios.', 'danger')
            return render_template('register.html')

        existing_cliente = Cliente.query.filter_by(email=email).first()
        if existing_cliente:
            flash('Este email já está cadastrado. Faça login ou use outro email.', 'danger')
            return render_template('register.html')

        data_nascimento = None
        if nascimento_str:
            try:
                # Converte a string da data para um objeto date
                data_nascimento = datetime.strptime(nascimento_str, '%Y-%m-%d').date() 
            except ValueError:
                flash('Formato de data de nascimento inválido. Use AAAA-MM-DD.', 'danger')
                return render_template('register.html')

        try:
            new_cliente = Cliente(
                nome=nome,
                email=email,
                telefone=telefone,
                data_nascimento=data_nascimento # Use o objeto date convertido
            )
            new_cliente.set_password(senha)
            db.session.add(new_cliente)
            db.session.commit()
            flash('Cadastro realizado com sucesso! Faça login para continuar.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar: {str(e)}', 'danger')
            print(f"Erro de cadastro: {e}")
            return render_template('register.html')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'client_id' in session:
        flash('Você já está logado.', 'info')
        current_client = get_current_logged_in_cliente()
        if is_admin(current_client):
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('client_profile'))

    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')

        cliente = Cliente.query.filter_by(email=email).first()

        if cliente and cliente.check_password(senha):
            session['client_id'] = cliente.id_cliente
            flash('Login realizado com sucesso!', 'success')
            next_page = request.args.get('next')

            if is_admin(cliente):
                return redirect(next_page or url_for('admin_dashboard'))
            else:
                return redirect(next_page or url_for('client_profile'))
        else:
            flash('Email ou senha inválidos.', 'danger')
            return render_template('login.html')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('client_id', None)
    flash('Você foi desconectado.', 'info')
    return redirect(url_for('index'))

@app.route('/client_profile')
@login_required_custom
def client_profile():
    cliente = get_current_logged_in_cliente()
    if not cliente: 
        flash('Você precisa estar logado para ver seu perfil.', 'warning')
        return redirect(url_for('login'))
    
    if is_admin(cliente):
        return redirect(url_for('admin_dashboard'))

    return render_template('client_profile.html', cliente=cliente)

@app.route('/admin_dashboard')
@admin_required_custom
def admin_dashboard():
    admin_cliente = get_current_logged_in_cliente() 
    return render_template('admin_dashboard.html', admin_cliente=admin_cliente)


if __name__ == "__main__":
    with app.app_context():
        #db.create_all() 
        print("As tabelas já foram criadas ou serão criadas se descomentar db.create_all().")
    app.run(debug=True)
