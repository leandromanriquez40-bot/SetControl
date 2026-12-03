from datetime import datetime
import pandas as pd
import streamlit as st
from supabase import create_client
from postgrest.exceptions import APIError

st.set_page_config(page_title="SetControl", page_icon="💪", layout="wide")

# Identidad visual profesional SetControl
st.markdown("""
<style>
:root { --sc-bg:#0b1110; --sc-panel:#121c19; --sc-line:#263a32; --sc-green:#b6f34a; --sc-muted:#9aaca4; }
.stApp { background: radial-gradient(ellipse at 12% 0%, #17291f 0%, #0b1110 42%, #090e0d 100%); color:#edf5ef; }
[data-testid="stHeader"] { background:rgba(9,14,13,.82); }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#101b17 0%,#0b1210 100%); border-right:1px solid #263a32; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#dce9e1; }
.stApp h1,.stApp h2,.stApp h3 { color:#f2f8f3; letter-spacing:-.035em; }
.stApp h1 { font-weight:800; }
.stCaption, [data-testid="stCaptionContainer"] { color:var(--sc-muted); }
[data-testid="stMetric"] { background:linear-gradient(145deg,#17251f,#111a17); border:1px solid #2b4036; padding:18px 20px; border-radius:16px; box-shadow:0 8px 24px rgba(0,0,0,.18); }
[data-testid="stMetricLabel"] { color:#a9bbb1; }
[data-testid="stMetricValue"] { color:var(--sc-green); font-weight:800; }
.stButton > button, .stFormSubmitButton > button { background:var(--sc-green); color:#10170d; border:0; border-radius:10px; font-weight:750; min-height:2.7rem; transition:all .18s ease; }
.stButton > button:hover, .stFormSubmitButton > button:hover { background:#c9ff70; color:#10170d; border:0; transform:translateY(-1px); }
.stDownloadButton > button { border:1px solid #526d5d; color:#e8f3eb; background:#17231d; border-radius:10px; }
[data-testid="stTabs"] button[aria-selected="true"] { color:var(--sc-green); border-bottom-color:var(--sc-green); }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid #293b33; border-radius:12px; overflow:hidden; }
input, textarea { border-radius:9px !important; }
[data-baseweb="select"] > div { border-radius:9px; }
hr { border-color:#293b33; }
[data-testid="stExpander"] { border:1px solid #293b33; border-radius:12px; background:rgba(18,28,25,.7); }
[data-testid="stAlert"] { border-radius:12px; }
@media (max-width: 700px) { .block-container { padding:1.1rem .85rem 2rem; } [data-testid="stMetric"] { padding:13px; } .stApp h1 { font-size:1.8rem; } }
</style>
""", unsafe_allow_html=True)


# Cliente Supabase con sesión individual para cada usuario.
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

if "access_token" not in st.session_state:
    st.session_state.access_token = None
if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None

# Restaurar la sesión autenticada en cada actualización de Streamlit.
if st.session_state.access_token and st.session_state.refresh_token:
    try:
        supabase.auth.set_session(st.session_state.access_token, st.session_state.refresh_token)
    except Exception:
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.session_state.user_id = None


def pantalla_acceso():
    st.title("💪 SetControl")
    st.subheader("Acceso a tu cuenta")
    pestaña_login, pestaña_registro = st.tabs(["Iniciar sesión", "Crear cuenta"])

    with pestaña_login:
        with st.form("formulario_inicio_sesion"):
            correo = st.text_input("Correo electrónico", key="login_correo")
            clave = st.text_input("Contraseña", type="password", key="login_clave")
            entrar = st.form_submit_button("Iniciar sesión", use_container_width=True)
        if entrar:
            try:
                respuesta = supabase.auth.sign_in_with_password({"email": correo.strip(), "password": clave})
                sesion = respuesta.session
                usuario = respuesta.user
                if sesion and usuario:
                    st.session_state.access_token = sesion.access_token
                    st.session_state.refresh_token = sesion.refresh_token
                    st.session_state.user_id = usuario.id
                    st.rerun()
                else:
                    st.error("No se inició la sesión. Revisa tu correo y confirma la cuenta.")
            except Exception as e:
                st.error("No se pudo iniciar sesión. Revisa el correo, la contraseña y la confirmación del correo electrónico.")

    with pestaña_registro:
        with st.form("formulario_crear_cuenta"):
            nuevo_correo = st.text_input("Correo electrónico", key="registro_correo")
            nueva_clave = st.text_input("Contraseña (mínimo 6 caracteres)", type="password", key="registro_clave")
            repetir_clave = st.text_input("Repite la contraseña", type="password")
            crear = st.form_submit_button("Crear cuenta", use_container_width=True)
        if crear:
            if not nuevo_correo.strip() or len(nueva_clave) < 6:
                st.warning("Escribe un correo válido y una contraseña de al menos 6 caracteres.")
            elif nueva_clave != repetir_clave:
                st.warning("Las contraseñas no coinciden.")
            else:
                try:
                    respuesta = supabase.auth.sign_up({"email": nuevo_correo.strip(), "password": nueva_clave})
                    if respuesta.session and respuesta.user:
                        st.session_state.access_token = respuesta.session.access_token
                        st.session_state.refresh_token = respuesta.session.refresh_token
                        st.session_state.user_id = respuesta.user.id
                        st.success("Cuenta creada correctamente.")
                        st.rerun()
                    else:
                        st.success("Cuenta creada. Revisa tu correo y confirma la dirección antes de iniciar sesión.")
                except Exception:
                    st.error("No se pudo crear la cuenta. Comprueba si el correo ya está registrado.")


def obtener_deportistas():
    r = (supabase.table("deportistas").select("id,nombre,fecha_registro")
         .eq("user_id", st.session_state.user_id).order("nombre").execute())
    return r.data or []


def guardar_deportista(nombre):
    existente = (supabase.table("deportistas").select("id")
                 .eq("user_id", st.session_state.user_id).ilike("nombre", nombre).execute())
    if existente.data:
        raise ValueError("Ese deportista ya existe en tu cuenta.")
    return supabase.table("deportistas").insert({
        "nombre": nombre,
        "fecha_registro": datetime.now().strftime("%Y-%m-%d"),
        "user_id": st.session_state.user_id
    }).execute()


def eliminar_deportista(deportista_id):
    nombre = obtener_nombre_deportista(deportista_id)
    r = (supabase.table("entrenamientos").select("id")
         .eq("deportista", nombre).eq("user_id", st.session_state.user_id).execute())
    cantidad = len(r.data or [])
    if cantidad:
        return False, cantidad
    (supabase.table("deportistas").delete().eq("id", deportista_id)
     .eq("user_id", st.session_state.user_id).execute())
    return True, 0


def obtener_nombre_deportista(deportista_id):
    r = (supabase.table("deportistas").select("nombre").eq("id", deportista_id)
         .eq("user_id", st.session_state.user_id).single().execute())
    return r.data["nombre"]


def guardar_entrenamiento(datos):
    (fecha, deportista, ejercicio, peso, series, reps, rir, volumen, rm,
     duracion_minutos, rpe, carga_interna_ua) = datos
    # Verificar que el deportista pertenece a la cuenta activa.
    dueño = (supabase.table("deportistas").select("id").eq("nombre", deportista)
             .eq("user_id", st.session_state.user_id).execute())
    if not dueño.data:
        raise ValueError("El deportista seleccionado no pertenece a tu cuenta.")
    registro = {
        "fecha": fecha, "deportista": deportista, "ejercicio": ejercicio,
        "peso": peso, "serie": series, "repeticiones": reps, "rir": rir,
        "volumen": volumen, "rm_estimado": rm,
        "duracion_minutos": duracion_minutos, "rpe": rpe,
        "carga_interna_ua": carga_interna_ua,
        "user_id": st.session_state.user_id
    }
    return supabase.table("entrenamientos").insert(registro, returning="minimal").execute()


def actualizar_entrenamiento(registro_id, deportista, ejercicio, peso, series, reps, rir,
                             duracion_minutos, rpe):
    volumen = float(peso) * int(series) * int(reps)
    rm = float(peso) * (1 + int(reps) / 30) if int(reps) <= 12 else None
    carga_interna_ua = int(duracion_minutos) * float(rpe)
    cambios = {
        "deportista": deportista, "ejercicio": ejercicio, "peso": float(peso),
        "serie": int(series), "repeticiones": int(reps), "rir": int(rir),
        "volumen": volumen, "rm_estimado": rm,
        "duracion_minutos": int(duracion_minutos), "rpe": float(rpe),
        "carga_interna_ua": carga_interna_ua
    }
    return (supabase.table("entrenamientos").update(cambios).eq("id", int(registro_id))
            .eq("user_id", st.session_state.user_id).execute())


def eliminar_entrenamiento(registro_id):
    return (supabase.table("entrenamientos").delete().eq("id", int(registro_id))
            .eq("user_id", st.session_state.user_id).execute())


def obtener_historial():
    r = (supabase.table("entrenamientos").select(
        "id,fecha,deportista,ejercicio,peso,serie,repeticiones,rir,volumen,rm_estimado,duracion_minutos,rpe,carga_interna_ua")
        .eq("user_id", st.session_state.user_id)
        .order("fecha", desc=True).order("id", desc=True).execute())
    filas = r.data or []
    columnas = ["ID", "Fecha", "Deportista", "Ejercicio", "Peso (kg)", "Series",
                "Repeticiones", "RIR", "Volumen (kg)", "1RM estimado (kg)",
                "Duración (min)", "RPE", "Carga interna (UA)"]
    if not filas:
        return pd.DataFrame(columns=columnas)
    return pd.DataFrame(filas).rename(columns={
        "id": "ID", "fecha": "Fecha", "deportista": "Deportista",
        "ejercicio": "Ejercicio", "peso": "Peso (kg)", "serie": "Series",
        "repeticiones": "Repeticiones", "rir": "RIR", "volumen": "Volumen (kg)",
        "rm_estimado": "1RM estimado (kg)", "duracion_minutos": "Duración (min)",
        "rpe": "RPE", "carga_interna_ua": "Carga interna (UA)"
    })


# No mostrar datos de la aplicación hasta iniciar sesión.
if not st.session_state.user_id:
    pantalla_acceso()
    st.stop()

st.sidebar.success("Sesión iniciada")
st.sidebar.button("Cerrar sesión", on_click=lambda: (supabase.auth.sign_out(),
    st.session_state.update({"access_token": None, "refresh_token": None, "user_id": None})))

st.title("💪 SetControl")
st.caption("Sistema de control del entrenamiento de fuerza")
pagina = st.sidebar.radio(
    "Menú principal",
    ["Inicio", "Deportistas", "Registrar entrenamiento", "Panel de rendimiento", "Progresión semanal", "Historial"]
)

try:
    if pagina == "Inicio":
        h, d = obtener_historial(), obtener_deportistas()
        st.header("Panel principal")
        a, b, c = st.columns(3)
        a.metric("Deportistas", len(d))
        b.metric("Entrenamientos", len(h))
        total = pd.to_numeric(h["Volumen (kg)"], errors="coerce").fillna(0).sum() if not h.empty else 0
        c.metric("Volumen acumulado", f"{total:,.1f} kg")
        st.info("Usa el menú para registrar deportistas, entrenamientos y revisar o corregir el historial.")

    elif pagina == "Deportistas":
        st.header("👥 Deportistas")
        with st.form("nuevo_deportista", clear_on_submit=True):
            nombre = st.text_input("Nombre del deportista")
            enviar = st.form_submit_button("Registrar deportista")
        if enviar:
            if not nombre.strip():
                st.warning("Escribe un nombre.")
            else:
                try:
                    guardar_deportista(nombre.strip())
                    st.success("Deportista registrado en Supabase.")
                    st.rerun()
                except ValueError as e:
                    st.warning(str(e))
                except APIError as e:
                    st.error(f"Supabase no pudo guardar el deportista: {e}")
        lista = obtener_deportistas()
        st.subheader("Registrados")
        if lista:
            st.dataframe(pd.DataFrame([{"Nombre": d["nombre"]} for d in lista]),
                         use_container_width=True, hide_index=True)
            st.subheader("Eliminar deportista")
            elegido = st.selectbox("Selecciona deportista", lista,
                                   format_func=lambda d: d["nombre"], key="borrar_deportista")
            if st.button("Eliminar deportista seleccionado"):
                ok, cantidad = eliminar_deportista(elegido["id"])
                if ok:
                    st.success("Deportista eliminado de Supabase.")
                    st.rerun()
                else:
                    st.error(f"No se eliminó: tiene {cantidad} entrenamiento(s). Primero conserva o elimina esos registros desde Historial.")
        else:
            st.info("Todavía no hay deportistas.")

    elif pagina == "Registrar entrenamiento":
        st.header("📋 Registrar entrenamiento")
        deportistas = obtener_deportistas()
        nombres = [d["nombre"] for d in deportistas]
        if not nombres:
            st.warning("Primero registra un deportista.")
        else:
            with st.form("nuevo_entrenamiento", clear_on_submit=True):
                deportista = st.selectbox("Deportista", nombres)
                opciones = ["Sentadilla", "Press banca", "Peso muerto", "Press militar", "Remo", "Otro"]
                ejercicio_op = st.selectbox("Ejercicio", opciones)
                ejercicio_otro = st.text_input("Nombre del ejercicio (si elegiste Otro)")
                peso = st.number_input("Peso utilizado (kg)", min_value=0.0, value=60.0, step=2.5)
                series = st.number_input("Series", min_value=1, max_value=20, value=3, step=1)
                reps = st.number_input("Repeticiones por serie", min_value=1, max_value=100, value=10, step=1)
                rir = st.selectbox("RIR", [0, 1, 2, 3, 4, 5])
                duracion_minutos = st.number_input("Duración de este ejercicio (min)", min_value=1, max_value=300, value=15, step=1)
                rpe = st.slider("Esfuerzo percibido (RPE 0-10)", min_value=0.0, max_value=10.0, value=7.0, step=0.5)
                guardar = st.form_submit_button("Guardar entrenamiento")
            if guardar:
                ejercicio = ejercicio_otro.strip() if ejercicio_op == "Otro" else ejercicio_op
                if not ejercicio:
                    st.error("Indica el ejercicio.")
                elif peso <= 0:
                    st.error("El peso debe ser mayor que cero.")
                else:
                    volumen = float(peso) * int(series) * int(reps)
                    rm = float(peso) * (1 + int(reps) / 30) if int(reps) <= 12 else None
                    carga_interna_ua = int(duracion_minutos) * float(rpe)
                    try:
                        guardar_entrenamiento((datetime.now().isoformat(timespec="seconds"),
                            deportista, ejercicio, float(peso), int(series), int(reps),
                            int(rir), volumen, rm, int(duracion_minutos), float(rpe),
                            carga_interna_ua))
                        st.success(f"Entrenamiento guardado. Volumen: {volumen:,.1f} kg | " +
                                   f"Carga interna: {carga_interna_ua:,.1f} UA" +
                                   (f" | 1RM estimado: {rm:.1f} kg" if rm is not None else ""))
                    except ValueError as e:
                        st.warning(str(e))
                    except APIError as e:
                        st.error(f"Supabase no pudo guardar el entrenamiento: {e}")
    elif pagina == "Panel de rendimiento":
        st.header("📊 Panel de rendimiento general")

        h = obtener_historial()

        if h.empty:
            st.info("Todavía no hay entrenamientos registrados.")
        else:
            total_entrenamientos = len(h)
            volumen_total = pd.to_numeric(h["Volumen (kg)"], errors="coerce").sum()
            peso_maximo = pd.to_numeric(h["Peso (kg)"], errors="coerce").max()
            mejor_rm = pd.to_numeric(h["1RM estimado (kg)"], errors="coerce").max()
            carga_total = pd.to_numeric(h["Carga interna (UA)"], errors="coerce").sum()

            col1, col2, col3 = st.columns(3)
            col1.metric("Entrenamientos", total_entrenamientos)
            col2.metric("Volumen acumulado", f"{volumen_total:,.1f} kg")
            col3.metric("Peso máximo", f"{peso_maximo:,.1f} kg")

            col4, col5 = st.columns(2)
            col4.metric("Mejor 1RM estimado", f"{mejor_rm:,.1f} kg" if pd.notna(mejor_rm) else "—")
            col5.metric("Carga interna acumulada", f"{carga_total:,.1f} UA")

            st.subheader("Resumen por deportista")
            resumen_deportistas = h.groupby("Deportista").agg(
                Entrenamientos=("ID", "count"),
                Volumen_total=("Volumen (kg)", "sum"),
                Peso_maximo=("Peso (kg)", "max")
            ).reset_index()

            st.dataframe(resumen_deportistas, use_container_width=True, hide_index=True)
            st.subheader("Volumen acumulado por deportista")

            st.bar_chart(
                resumen_deportistas,
                x="Deportista",
                y="Volumen_total",
                use_container_width=True
            )
            st.subheader("Peso máximo por deportista")

            st.bar_chart(
                resumen_deportistas,
                x="Deportista",
                y="Peso_maximo",
                use_container_width=True
            )
    elif pagina == "Progresión semanal":
        st.header("📈 Progresión semanal")
        st.caption("Seguimiento del rendimiento por deportista y ejercicio, agrupado por semana.")

        h = obtener_historial()
        if h.empty:
            st.info("Registra entrenamientos para comenzar a visualizar la progresión.")
        else:
            h["Fecha_dt"] = pd.to_datetime(h["Fecha"], errors="coerce")
            h = h.dropna(subset=["Fecha_dt"]).copy()
            if h.empty:
                st.warning("No se encontraron fechas válidas en el historial.")
            else:
                deportistas_p = sorted(h["Deportista"].dropna().unique().tolist())
                deportista_p = st.selectbox("Deportista", deportistas_p, key="prog_deportista")
                hp = h[h["Deportista"] == deportista_p].copy()

                ejercicios_p = sorted(hp["Ejercicio"].dropna().unique().tolist())
                ejercicio_p = st.selectbox("Ejercicio", ejercicios_p, key="prog_ejercicio")
                hp = hp[hp["Ejercicio"] == ejercicio_p].copy()


                # La semana se define de lunes a domingo (ISO).
                hp["Inicio semana"] = hp["Fecha_dt"].dt.to_period("W-SUN").dt.start_time
                hp["Semana"] = hp["Inicio semana"].dt.strftime("%d/%m/%Y")

                metrica = st.selectbox(
                                    "Indicador de progresión",
                                    [
                                        "Peso máximo (kg)",
                                        "Volumen semanal (kg)",
                                        "1RM estimado máximo (kg)",
                                        "Carga interna semanal (UA)"
                                    ],
                                    key="prog_metrica"
                                )

                # La semana se define de lunes a domingo.
                hp["Inicio semana"] = hp["Fecha_dt"].dt.to_period("W-SUN").dt.start_time
                hp["Semana"] = hp["Inicio semana"].dt.strftime("%d/%m/%Y")

                if metrica == "Peso máximo (kg)":
                    hp["valor"] = pd.to_numeric(hp["Peso (kg)"], errors="coerce")
                    resumen = hp.groupby(["Inicio semana", "Semana"], as_index=False)["valor"].max()
                    etiqueta = "Peso máximo (kg)"

                elif metrica == "Volumen semanal (kg)":
                    hp["valor"] = pd.to_numeric(hp["Volumen (kg)"], errors="coerce")
                    resumen = hp.groupby(["Inicio semana", "Semana"], as_index=False)["valor"].sum()
                    etiqueta = "Volumen semanal (kg)"

                elif metrica == "1RM estimado máximo (kg)":
                    hp["valor"] = pd.to_numeric(hp["1RM estimado (kg)"], errors="coerce")
                    resumen = hp.groupby(["Inicio semana", "Semana"], as_index=False)["valor"].max()
                    etiqueta = "1RM estimado máximo (kg)"

                else:
                    hp["valor"] = pd.to_numeric(hp["Carga interna (UA)"], errors="coerce").fillna(0)
                    resumen = hp.groupby(["Inicio semana", "Semana"], as_index=False)["valor"].sum()
                    etiqueta = "Carga interna semanal (UA)"

                
                resumen = resumen.sort_values("Inicio semana").reset_index(drop=True)

                # Comparación semanal
                resumen["Semana anterior"] = resumen["Semana"].shift(1)
                resumen["Valor semana anterior"] = resumen["valor"].shift(1)
                resumen["Cambio"] = resumen["valor"].diff()

                variaciones = []
                for i in range(len(resumen)):
                    if i == 0:
                        variaciones.append(None)
                    else:
                        anterior = resumen.iloc[i - 1]["valor"]
                        actual = resumen.iloc[i]["valor"]

                        if anterior == 0:
                            variaciones.append(None)
                        else:
                            variaciones.append(
                                ((actual - anterior) / anterior) * 100
                            )

                resumen["Variación (%)"] = variaciones
                resumen["Variación (%)"] = pd.to_numeric(
    resumen["Variación (%)"],
    errors="coerce"
)
                if not resumen.empty:
                    primero = float(resumen.iloc[0]["valor"])
                    ultimo = float(resumen.iloc[-1]["valor"])

                    cambio_total = (
                        ((ultimo - primero) / primero) * 100
                        if primero != 0 else None
                    )

                    col1, col2, col3, col4 = st.columns(4)

                    col1.metric("Semanas registradas", len(resumen))
                    col2.metric("Primer valor", f"{primero:,.2f}")
                    col3.metric("Último valor", f"{ultimo:,.2f}")
                    col4.metric(
                        "Cambio total",
                        f"{cambio_total:+.1f}%"
                        if cambio_total is not None
                        else "No calculable"
                    )

                    st.subheader(f"Evolución: {etiqueta}")

                    st.scatter_chart(
                        resumen,
                        x="Semana",
                        y="valor",
                        use_container_width=True
                    )
                    st.subheader("Evolución por entrenamiento")

                    sesiones = hp.sort_values("Fecha_dt").copy()
                    sesiones["Fecha"] = sesiones["Fecha_dt"].dt.strftime("%d/%m/%Y")

                    st.line_chart(
                        sesiones,
                        x="Fecha",
                        y="valor",
                        use_container_width=True
                    )
                   # Tabla comparativa entre semanas
                    st.subheader("Comparación entre semanas")

                    comparacion = resumen[
                        [
                            "Semana anterior",
                            "Semana",
                            "Valor semana anterior",
                            "valor",
                            "Cambio",
                            "Variación (%)"
                        ]
                    ].copy()

                    comparacion = comparacion.rename(columns={
                        "Semana": "Semana actual",
                        "valor": etiqueta,
                        "Cambio": "Cambio absoluto"
                    })

                    comparacion["Valor semana anterior"] = (
                        comparacion["Valor semana anterior"].round(2)
                    )

                    comparacion[etiqueta] = (
                        comparacion[etiqueta].round(2)
                    )

                    comparacion["Cambio absoluto"] = (
                        comparacion["Cambio absoluto"].round(2)
                    )

                    
                    comparacion["Variación (%)"] = pd.to_numeric(
                        comparacion["Variación (%)"],
                        errors="coerce"
                    ).round(2)


                    comparacion["Semana anterior"] = (
                        comparacion["Semana anterior"].fillna("Primera semana")
                    )
                    comparacion = comparacion.fillna("—")
                    st.dataframe(
                        comparacion,
                        use_container_width=True,
                        hide_index=True
                    )

                    # Tabla de progresión semanal
                    st.subheader("Tabla de progresión semanal")

                    tabla = resumen[
                        ["Semana", "valor", "Cambio", "Variación (%)"]
                    ].copy()

                    tabla = tabla.rename(columns={
                        "valor": etiqueta,
                        "Cambio": "Cambio absoluto"
                    })

                    tabla["Cambio absoluto"] = (
                        tabla["Cambio absoluto"].round(2)
                    )

                    tabla["Variación (%)"] = (
                        tabla["Variación (%)"].round(2)
                    )

                    st.dataframe(
                        tabla.replace(["None", "none"], "—").fillna("—"),
                        use_container_width=True,
                        hide_index=True
                    )

                    st.download_button(
                        "Descargar progresión CSV",
                        comparacion.to_csv(index=False).encode("utf-8-sig"),
                        "setcontrol_comparacion_semanal.csv",
                        "text/csv"
                    )

                    st.caption(
                        "Las semanas van de lunes a domingo. "
                        "El peso máximo y el 1RM se resumen con el máximo semanal; "
                        "el volumen y la carga interna se suman. "
                        "La variación compara cada semana con la anterior."
                    )


    elif pagina == "Historial":
        st.header("📊 Historial de entrenamientos")
        h = obtener_historial()
        if h.empty:
            st.info("Todavía no hay entrenamientos registrados.")
        else:
            fd = ["Todos"] + sorted(h["Deportista"].dropna().unique().tolist())
            filtro_d = st.selectbox("Filtrar deportista", fd)
            if filtro_d != "Todos":
                h = h[h["Deportista"] == filtro_d]
            fe = ["Todos"] + sorted(h["Ejercicio"].dropna().unique().tolist())
            filtro_e = st.selectbox("Filtrar ejercicio", fe)
            if filtro_e != "Todos":
                h = h[h["Ejercicio"] == filtro_e]
            st.metric("Registros encontrados", len(h))
            st.dataframe(h.drop(columns=["ID"]), use_container_width=True, hide_index=True)
            st.download_button("Descargar historial CSV",
                h.drop(columns=["ID"]).to_csv(index=False).encode("utf-8-sig"),
                "historial_setcontrol.csv", "text/csv")
            st.divider()
            st.subheader("Corregir o eliminar un entrenamiento")
            registro_id = st.selectbox("ID del registro", h["ID"].astype(int).tolist())
            fila = h[h["ID"] == registro_id].iloc[0]
            nombres = [d["nombre"] for d in obtener_deportistas()]
            indice = nombres.index(fila["Deportista"]) if fila["Deportista"] in nombres else 0
            with st.form("editar_entrenamiento"):
                nuevo_deportista = st.selectbox("Deportista", nombres, index=indice)
                nuevo_ejercicio = st.text_input("Ejercicio", str(fila["Ejercicio"]))
                nuevo_peso = st.number_input("Peso (kg)", min_value=0.1, value=float(fila["Peso (kg)"]), step=2.5)
                nuevas_series = st.number_input("Series", min_value=1, max_value=20, value=int(fila["Series"]))
                nuevas_reps = st.number_input("Repeticiones", min_value=1, max_value=100, value=int(fila["Repeticiones"]))
                nuevo_rir = st.selectbox("RIR", [0, 1, 2, 3, 4, 5], index=int(fila["RIR"]))
                duracion_actual = fila.get("Duración (min)")
                duracion_actual = 15 if pd.isna(duracion_actual) else int(duracion_actual)
                rpe_actual = fila.get("RPE")
                rpe_actual = 7.0 if pd.isna(rpe_actual) else float(rpe_actual)
                nueva_duracion = st.number_input("Duración (min)", min_value=1, max_value=300, value=duracion_actual, step=1)
                nuevo_rpe = st.slider("RPE (0-10)", min_value=0.0, max_value=10.0, value=rpe_actual, step=0.5)
                guardar_cambios = st.form_submit_button("Guardar correcciones")
            if guardar_cambios:
                if not nuevo_ejercicio.strip():
                    st.error("El ejercicio no puede quedar vacío.")
                else:
                    try:
                        actualizar_entrenamiento(registro_id, nuevo_deportista,
                            nuevo_ejercicio.strip(), nuevo_peso, nuevas_series, nuevas_reps,
                            nuevo_rir, nueva_duracion, nuevo_rpe)
                        st.success("Registro corregido en Supabase.")
                        st.rerun()
                    except APIError as e:
                        st.error(f"No se pudo actualizar: {e}")
            confirmar = st.checkbox("Confirmo que quiero eliminar este entrenamiento")
            if st.button("Eliminar entrenamiento seleccionado", disabled=not confirmar):
                try:
                    eliminar_entrenamiento(registro_id)
                    st.success("Entrenamiento eliminado de Supabase.")
                    st.rerun()
                except APIError as e:
                    st.error(f"No se pudo eliminar: {e}")

except APIError as e:
    st.error(f"Error de comunicación con Supabase: {e}")
    st.info("Comprueba que los nombres de las columnas coincidan con los usados por SetControl.")

st.divider()
st.caption("SetControl | Control del entrenamiento de fuerza")