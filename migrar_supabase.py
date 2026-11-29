import sqlite3
import streamlit as st
from supabase import create_client

DB = sqlite3.connect("setcontrol.db")
DB.row_factory = sqlite3.Row

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# Migrar deportistas
deportistas = DB.execute(
    "SELECT * FROM deportistas"
).fetchall()

for d in deportistas:
    supabase.table("deportistas").upsert(dict(d)).execute()

# Migrar entrenamientos
entrenamientos = DB.execute(
    "SELECT * FROM entrenamientos"
).fetchall()

for e in entrenamientos:
    datos = dict(e)
    datos["serie"] = datos.pop("series")
    supabase.table("entrenamientos").upsert(datos).execute()

print("MIGRACION COMPLETADA")
print("Deportistas:", len(deportistas))
print("Entrenamientos:", len(entrenamientos))

DB.close()