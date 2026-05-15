import os

from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash
from datetime import datetime
from dotenv import load_dotenv
import psycopg

app = Flask(__name__)
app.secret_key = 'wiwis1_ss_26R'

load_dotenv()
# 🔌 CONEXIÓN A POSTGRESQL
def get_db():
    return psycopg.connect(os.getenv("DATABASE_URL"))

# 🏠 INICIO
@app.route('/')
def home():
    return redirect('/login')

# 🧪 PRUEBA BD
@app.route('/test-db')
def test_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM componentes")
    total = cur.fetchone()
    cur.close()
    conn.close()
    return f"Total de registros: {total}"

# 🔐 LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form['usuario']
        password = request.form['password']

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT password, rol FROM usuarios WHERE username = %s",
            (user,)
        )
        resultado = cur.fetchone()
        cur.close()
        conn.close()

        if resultado:
            password_db = resultado[0]
            rol = resultado[1]
            if check_password_hash(password_db, password):
                session['usuario'] = user
                session['rol'] = rol
                return redirect('/inventario')

        flash('❌ Usuario o contraseña incorrectos', 'danger')
        return redirect('/login')

    return render_template('login.html')

# 🚪 LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# 📊 INVENTARIO
@app.route('/inventario')
def inventario():
    if 'usuario' not in session:
        return redirect('/login')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, matricula, cantidad,
               tipo, caja, apartado, link
        FROM componentes
        WHERE eliminado = FALSE
        ORDER BY id DESC
        LIMIT 15
    """)
    datos = cur.fetchall()
    cur.close()
    conn.close()

    return render_template('inventario.html', datos=datos)

# 📋 INVENTARIO COMPLETO
@app.route('/inventario_completo')
def inventario_completo():
    if 'usuario' not in session:
        return redirect('/login')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, matricula, cantidad,
               tipo, caja, apartado, link
        FROM componentes
        WHERE eliminado = FALSE
        ORDER BY id DESC
    """)
    datos = cur.fetchall()
    cur.close()
    conn.close()

    return render_template('inventario_completo.html', datos=datos)

# ➕ AGREGAR COMPONENTE
@app.route('/agregar', methods=['GET', 'POST'])
def agregar():
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    if request.method == 'POST':
        nombre   = request.form['nombre']
        matricula = request.form['matricula']
        cantidad = request.form['cantidad']
        tipo     = request.form['tipo']
        caja     = request.form['caja']
        apartado = request.form['apartado']
        link     = request.form['link']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO componentes
            (nombre, matricula, cantidad, tipo, caja, apartado, link)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (nombre, matricula, cantidad, tipo, caja, apartado, link))
        conn.commit()
        cur.close()
        conn.close()

        flash('✅ Componente agregado correctamente', 'success')
        return redirect('/inventario')

    return render_template('agregar.html')

# ✏️ EDITAR
@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        nombre    = request.form['nombre']
        matricula = request.form['matricula']
        cantidad  = request.form['cantidad']
        tipo      = request.form['tipo']
        caja      = request.form['caja']
        apartado  = request.form['apartado']
        link      = request.form['link']

        cur.execute("""
            UPDATE componentes SET
                nombre    = %s,
                matricula = %s,
                cantidad  = %s,
                tipo      = %s,
                caja      = %s,
                apartado  = %s,
                link      = %s
            WHERE id = %s
        """, (nombre, matricula, cantidad, tipo, caja, apartado, link, id))
        conn.commit()
        cur.close()
        conn.close()

        flash('✏️ Componente actualizado correctamente', 'warning')
        return redirect('/inventario')

    cur.execute("""
        SELECT nombre, matricula, cantidad,
               tipo, caja, apartado, link
        FROM componentes
        WHERE id = %s
    """, (id,))
    dato = cur.fetchone()
    cur.close()
    conn.close()

    return render_template('editar.html', dato=dato, id=id)

# ❌ ELIMINAR (soft delete)
@app.route('/eliminar/<int:id>')
def eliminar(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    usuario = session['usuario']

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE componentes
        SET eliminado          = TRUE,
            eliminado_por      = %s,
            fecha_eliminacion  = %s
        WHERE id = %s
    """, (usuario, datetime.now(), id))
    conn.commit()
    cur.close()
    conn.close()

    flash('🗑️ Componente eliminado', 'danger')
    return redirect('/inventario')

# 🗑️ ELIMINADOS
@app.route('/eliminados')
def eliminados():
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, matricula, cantidad,
               eliminado_por, fecha_eliminacion
        FROM componentes
        WHERE eliminado = TRUE
        ORDER BY fecha_eliminacion DESC
    """)
    datos = cur.fetchall()
    cur.close()
    conn.close()

    return render_template('eliminados.html', datos=datos)

# ♻️ RECUPERAR
@app.route('/recuperar/<int:id>')
def recuperar(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE componentes
        SET eliminado = FALSE
        WHERE id = %s
    """, (id,))
    conn.commit()
    cur.close()
    conn.close()

    flash('♻️ Componente recuperado correctamente', 'success')
    return redirect('/eliminados')

# 💀 ELIMINAR PERMANENTE
@app.route('/eliminar_permanente/<int:id>')
def eliminar_permanente(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':        # ← bug: faltaba protección de rol
        return redirect('/inventario')

    conn = get_db()                          # ← bug: era get_conection() con typo
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM componentes WHERE id = %s",
        (id,)
    )
    conn.commit()
    cur.close()
    conn.close()

    flash('💀 Componente eliminado permanentemente', 'danger')
    return redirect('/eliminados')

# ▶️ EJECUTAR
if __name__ == '__main__':
    app.run(debug=True)