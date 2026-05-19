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
        nombre    = request.form['nombre']
        matricula = request.form['matricula']
        cantidad  = request.form['cantidad']
        tipo      = request.form['tipo']
        caja      = request.form['caja']
        apartado  = request.form['apartado']
        link      = request.form['link']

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

# ✏️ EDITAR COMPONENTE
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

# ❌ ELIMINAR COMPONENTE (soft delete)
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
        SET eliminado         = TRUE,
            eliminado_por     = %s,
            fecha_eliminacion = %s
        WHERE id = %s
    """, (usuario, datetime.now(), id))
    conn.commit()
    cur.close()
    conn.close()

    flash('🗑️ Componente eliminado', 'danger')
    return redirect('/inventario')

# 🗑️ ELIMINADOS COMPONENTES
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

# ♻️ RECUPERAR COMPONENTE
@app.route('/recuperar/<int:id>')
def recuperar(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE componentes SET eliminado = FALSE WHERE id = %s", (id,))
    conn.commit()
    cur.close()
    conn.close()

    flash('♻️ Componente recuperado correctamente', 'success')
    return redirect('/eliminados')

# 💀 ELIMINAR PERMANENTE COMPONENTE
@app.route('/eliminar_permanente/<int:id>')
def eliminar_permanente(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/inventario')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM componentes WHERE id = %s", (id,))
    conn.commit()
    cur.close()
    conn.close()

    flash('💀 Componente eliminado permanentemente', 'danger')
    return redirect('/eliminados')


# ============================================================
# 📚 BIBLIOTECA DIGITAL
# ============================================================

# 📚 VER BIBLIOTECA
@app.route('/biblioteca')
def biblioteca():
    if 'usuario' not in session:
        return redirect('/login')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, autor, titulo, fecha, tipo, link
        FROM documentos
        WHERE eliminado = FALSE OR eliminado IS NULL
        ORDER BY fecha DESC
    """)
    datos = cur.fetchall()

    # Obtener tipos únicos
    cur.execute("""
        SELECT DISTINCT tipo FROM documentos
        WHERE (eliminado = FALSE OR eliminado IS NULL)
        AND tipo IS NOT NULL
        ORDER BY tipo
    """)
    tipos = [row[0] for row in cur.fetchall()]

    cur.close()
    conn.close()

    return render_template('biblioteca.html', datos=datos, tipos=tipos)

# ➕ AGREGAR TESIS
@app.route('/biblioteca/agregar', methods=['GET', 'POST'])
def agregar_tesis():
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    if request.method == 'POST':
        autor  = request.form['autor']
        titulo = request.form['titulo']
        fecha  = request.form['fecha']
        tipo   = request.form['tipo']
        link   = request.form['link']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO documentos (autor, titulo, fecha, tipo, link)
            VALUES (%s, %s, %s, %s, %s)
        """, (autor, titulo, fecha, tipo, link))
        conn.commit()
        cur.close()
        conn.close()

        flash('✅ Tesis agregada correctamente', 'success')
        return redirect('/biblioteca')

    return render_template('agregar_tesis.html')

# ✏️ EDITAR TESIS
@app.route('/biblioteca/editar/<int:id>', methods=['GET', 'POST'])
def editar_tesis(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        autor  = request.form['autor']
        titulo = request.form['titulo']
        fecha  = request.form['fecha']
        tipo   = request.form['tipo']
        link   = request.form['link']

        cur.execute("""
            UPDATE documentos SET
                autor  = %s,
                titulo = %s,
                fecha  = %s,
                tipo   = %s,
                link   = %s
            WHERE id = %s
        """, (autor, titulo, fecha, tipo, link, id))
        conn.commit()
        cur.close()
        conn.close()

        flash('✏️ Tesis actualizada correctamente', 'warning')
        return redirect('/biblioteca')

    cur.execute("""
        SELECT autor, titulo, fecha, tipo, link
        FROM documentos WHERE id = %s
    """, (id,))
    dato = cur.fetchone()
    cur.close()
    conn.close()

    return render_template('editar_tesis.html', dato=dato, id=id)

# ❌ ELIMINAR TESIS (soft delete)
@app.route('/biblioteca/eliminar/<int:id>')
def eliminar_tesis(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    usuario = session['usuario']

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE documentos
        SET eliminado         = TRUE,
            eliminado_por     = %s,
            fecha_eliminacion = %s
        WHERE id = %s
    """, (usuario, datetime.now(), id))
    conn.commit()
    cur.close()
    conn.close()

    flash('🗑️ Tesis eliminada', 'danger')
    return redirect('/biblioteca')

# 🗑️ TESIS ELIMINADAS
@app.route('/biblioteca/eliminadas')
def eliminadas_tesis():
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, autor, titulo, eliminado_por, fecha_eliminacion
        FROM documentos
        WHERE eliminado = TRUE
        ORDER BY fecha_eliminacion DESC
    """)
    datos = cur.fetchall()
    cur.close()
    conn.close()

    return render_template('eliminadas_tesis.html', datos=datos)

# ♻️ RECUPERAR TESIS
@app.route('/biblioteca/recuperar/<int:id>')
def recuperar_tesis(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE documentos SET eliminado = FALSE WHERE id = %s", (id,))
    conn.commit()
    cur.close()
    conn.close()

    flash('♻️ Tesis recuperada correctamente', 'success')
    return redirect('/biblioteca/eliminadas')

# 💀 ELIMINAR TESIS PERMANENTE
@app.route('/biblioteca/eliminar_permanente/<int:id>')
def eliminar_tesis_permanente(id):
    if 'usuario' not in session:
        return redirect('/login')

    if session.get('rol') != 'admin':
        return redirect('/biblioteca')

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM documentos WHERE id = %s", (id,))
    conn.commit()
    cur.close()
    conn.close()

    flash('💀 Tesis eliminada permanentemente', 'danger')
    return redirect('/biblioteca/eliminadas')


# ▶️ EJECUTAR
if __name__ == '__main__':
    app.run(debug=True)
