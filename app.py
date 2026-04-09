from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'clave_secreta_123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tienda.db'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))
    es_admin = db.Column(db.Boolean, default=False)

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    precio = db.Column(db.Float)
    descripcion = db.Column(db.String(300))
    imagen = db.Column(db.String(200), default='placeholder.jpg')

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

@app.route('/')
def index():
    productos = Producto.query.all()
    return render_template('index.html', productos=productos)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        usuario = Usuario.query.filter_by(email=email).first()
        if usuario and check_password_hash(usuario.password, password):
            login_user(usuario)
            return redirect(url_for('index'))
        flash('Email o contraseña incorrectos')
    return render_template('login.html')

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        nuevo_usuario = Usuario(email=email, password=password)
        db.session.add(nuevo_usuario)
        db.session.commit()
        flash('Cuenta creada, ya puedes iniciar sesión')
        return redirect(url_for('login'))
    return render_template('login.html', registro=True)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/carrito')
@login_required
def carrito():
    carrito = session.get('carrito', [])
    productos = []
    total = 0
    for item in carrito:
        p = Producto.query.get(item['id'])
        if p:
            productos.append({'producto': p, 'cantidad': item['cantidad']})
            total += p.precio * item['cantidad']
    return render_template('carrito.html', productos=productos, total=total)

@app.route('/añadir/<int:id>')
@login_required
def añadir_carrito(id):
    carrito = session.get('carrito', [])
    for item in carrito:
        if item['id'] == id:
            item['cantidad'] += 1
            session['carrito'] = carrito
            return redirect(url_for('index'))
    carrito.append({'id': id, 'cantidad': 1})
    session['carrito'] = carrito
    return redirect(url_for('index'))

@app.route('/admin')
@login_required
def admin():
    if not current_user.es_admin:
        return redirect(url_for('index'))
    productos = Producto.query.all()
    return render_template('admin.html', productos=productos)

@app.route('/admin/añadir', methods=['POST'])
@login_required
def admin_añadir():
    if not current_user.es_admin:
        return redirect(url_for('index'))
    nombre = request.form['nombre']
    precio = float(request.form['precio'])
    descripcion = request.form['descripcion']
    nuevo = Producto(nombre=nombre, precio=precio, descripcion=descripcion)
    db.session.add(nuevo)
    db.session.commit()
    return redirect(url_for('admin'))

@app.route('/admin/eliminar/<int:id>')
@login_required
def admin_eliminar(id):
    if not current_user.es_admin:
        return redirect(url_for('index'))
    producto = Producto.query.get(id)
    db.session.delete(producto)
    db.session.commit()
    return redirect(url_for('admin'))

with app.app_context():
    db.create_all()
    if not Usuario.query.filter_by(email='admin@tienda.com').first():
        admin = Usuario(
            email='admin@tienda.com',
            password=generate_password_hash('admin123'),
            es_admin=True
        )
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
