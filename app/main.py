import streamlit as st
import sqlite3
import pandas as pd

st.set_page_config(page_title="TradeFlex - Gestiune Portofolii", layout="wide")

def get_connection():
    conn = sqlite3.connect("tradeflex.db", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS SECTOARE (
        id_sector INTEGER PRIMARY KEY AUTOINCREMENT,
        nume_sector TEXT NOT NULL UNIQUE,
        descriere TEXT
    );

    CREATE TABLE IF NOT EXISTS ACTIVE (
        id_activ INTEGER PRIMARY KEY AUTOINCREMENT,
        id_sector INTEGER NOT NULL,
        simbol_ticker TEXT NOT NULL UNIQUE,
        denumire_companie TEXT NOT NULL,
        tip_activ TEXT CHECK (tip_activ IN ('ACTIUNE', 'ETF', 'OBLIGATIUNE')),
        FOREIGN KEY (id_sector) REFERENCES SECTOARE(id_sector)
    );

    CREATE TABLE IF NOT EXISTS UTILIZATORI (
        id_utilizator INTEGER PRIMARY KEY AUTOINCREMENT,
        nume TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        parola_hash TEXT NOT NULL,
        rol TEXT DEFAULT 'INVESTITOR'
    );

    CREATE TABLE IF NOT EXISTS PORTOFOLII (
        id_portofoliu INTEGER PRIMARY KEY AUTOINCREMENT,
        id_utilizator INTEGER NOT NULL,
        denumire TEXT NOT NULL,
        moneda TEXT DEFAULT 'USD',
        sold_cash REAL DEFAULT 0 CHECK (sold_cash >= 0),
        FOREIGN KEY (id_utilizator) REFERENCES UTILIZATORI(id_utilizator)
    );

    CREATE TABLE IF NOT EXISTS ORDINE (
        id_ordin INTEGER PRIMARY KEY AUTOINCREMENT,
        id_portofoliu INTEGER NOT NULL,
        id_activ INTEGER NOT NULL,
        tip_ordin TEXT CHECK (tip_ordin IN ('BUY', 'SELL')),
        cantitate_solicitata INTEGER CHECK (cantitate_solicitata > 0),
        pret_limita REAL CHECK (pret_limita > 0),
        status TEXT DEFAULT 'PLASAT' CHECK (status IN ('PLASAT', 'EXECUTAT', 'ANULAT')),
        FOREIGN KEY (id_portofoliu) REFERENCES PORTOFOLII(id_portofoliu),
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ)
    );
    """)

    cur.execute("SELECT COUNT(*) FROM SECTOARE")
    if cur.fetchone()[0] == 0:
        cur.executescript("""
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Tehnologie', 'IT, Software si Semi-conductori');
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Energie', 'Petrol, gaze si energie regenerabila');
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Finante', 'Banci si servicii financiare');

        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'AAPL', 'Apple Inc.', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'NVDA', 'NVIDIA Corporation', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'MSFT', 'Microsoft Corporation', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (2, 'XOM', 'Exxon Mobil Corp.', 'ACTIUNE');

        INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES ('Hossu Antonio', 'antonio@tradeflex.ro', 'hash_admin', 'ADMIN');
        INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES ('Popescu Ion', 'ion.popescu@gmail.com', 'hash_user1', 'INVESTITOR');

        INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (1, 'Portofoliu Main Admin', 'USD', 25000.00);
        INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (2, 'Tech Growth 2026', 'USD', 12500.50);

        INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) VALUES (2, 1, 'BUY', 50, 181.00, 'EXECUTAT');
        INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) VALUES (2, 2, 'BUY', 10, 900.00, 'PLASAT');
        """)
    conn.commit()
    conn.close()

init_db()

st.title("TradeFlex — Sistem de Gestiune a Portofoliilor Bursiere")
meniu = st.sidebar.radio("Navigare", ["Portofolii (CRUD)", "Ordine Tranzacționare (CRUD)", "Active & Sectoare"])

conn = get_connection()

# --- 1. CRUD PORTOFOLII ---
if meniu == "Portofolii (CRUD)":
    st.subheader("Administrare Portofolii")
    
    # READ
    df_port = pd.read_sql_query("""
        SELECT p.id_portofoliu, u.nume AS investitor, p.denumire, p.moneda, p.sold_cash
        FROM PORTOFOLII p JOIN UTILIZATORI u ON p.id_utilizator = u.id_utilizator
    """, conn)
    st.dataframe(df_port, use_container_width=True)

    col1, col2, col3 = st.columns(3)
    
    # CREATE
    with col1:
        st.markdown("**Adaugă Portofoliu Nou**")
        users = pd.read_sql_query("SELECT id_utilizator, nume FROM UTILIZATORI", conn)
        user_map = dict(zip(users['nume'], users['id_utilizator']))
        sel_user = st.selectbox("Investitor", list(user_map.keys()))
        denumire = st.text_input("Denumire Portofoliu")
        moneda = st.selectbox("Monedă", ["USD", "EUR", "RON"])
        sold = st.number_input("Sold inițial", min_value=0.0, value=5000.0)
        if st.button("Creează Portofoliu"):
            if denumire:
                conn.execute("INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (?, ?, ?, ?)",
                             (user_map[sel_user], denumire, moneda, sold))
                conn.commit()
                st.success("Portofoliu adăugat!")
                st.rerun()

    # UPDATE
    with col2:
        st.markdown("**Actualizează Sold Cash**")
        if not df_port.empty:
            port_ids = df_port['id_portofoliu'].tolist()
            upd_id = st.selectbox("ID Portofoliu (Update)", port_ids)
            new_sold = st.number_input("Noul Sold Cash", min_value=0.0, value=10000.0)
            if st.button("Actualizează Sold"):
                conn.execute("UPDATE PORTOFOLII SET sold_cash = ? WHERE id_portofoliu = ?", (new_sold, upd_id))
                conn.commit()
                st.success("Sold actualizat!")
                st.rerun()

    # DELETE
    with col3:
        st.markdown("**Șterge Portofoliu**")
        if not df_port.empty:
            del_id = st.selectbox("ID Portofoliu (Delete)", df_port['id_portofoliu'].tolist())
            if st.button("Șterge Portofoliu"):
                try:
                    conn.execute("DELETE FROM PORTOFOLII WHERE id_portofoliu = ?", (del_id,))
                    conn.commit()
                    st.warning("Portofoliu șters!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Nu se poate șterge: există ordine asociate acestui portofoliu!")

# --- 2. CRUD ORDINE ---
elif meniu == "Ordine Tranzacționare (CRUD)":
    st.subheader("Plasare și Gestiune Ordine")
    
    # READ
    df_ord = pd.read_sql_query("""
        SELECT o.id_ordin, p.denumire AS portofoliu, a.simbol_ticker, o.tip_ordin, 
               o.cantitate_solicitata, o.pret_limita, o.status
        FROM ORDINE o
        JOIN PORTOFOLII p ON o.id_portofoliu = p.id_portofoliu
        JOIN ACTIVE a ON o.id_activ = a.id_activ
    """, conn)
    st.dataframe(df_ord, use_container_width=True)

    col1, col2, col3 = st.columns(3)

    # CREATE
    with col1:
        st.markdown("**Plasează Ordin Nou**")
        ports = pd.read_sql_query("SELECT id_portofoliu, denumire FROM PORTOFOLII", conn)
        acts = pd.read_sql_query("SELECT id_activ, simbol_ticker FROM ACTIVE", conn)
        if not ports.empty and not acts.empty:
            p_map = dict(zip(ports['denumire'], ports['id_portofoliu']))
            a_map = dict(zip(acts['simbol_ticker'], acts['id_activ']))
            sel_p = st.selectbox("Portofoliu", list(p_map.keys()))
            sel_a = st.selectbox("Activ", list(a_map.keys()))
            tip = st.selectbox("Tip Ordin", ["BUY", "SELL"])
            cant = st.number_input("Cantitate", min_value=1, value=10)
            pret = st.number_input("Preț Limită", min_value=0.1, value=150.0)
            if st.button("Plasează Ordin"):
                conn.execute("""INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) 
                                VALUES (?, ?, ?, ?, ?, 'PLASAT')""",
                             (p_map[sel_p], a_map[sel_a], tip, cant, pret))
                conn.commit()
                st.success("Ordin plasat!")
                st.rerun()

    # UPDATE
    with col2:
        st.markdown("**Modifică Status Ordin**")
        if not df_ord.empty:
            ord_id = st.selectbox("ID Ordin (Update)", df_ord['id_ordin'].tolist())
            new_status = st.selectbox("Status Nou", ["PLASAT", "EXECUTAT", "ANULAT"])
            if st.button("Salvează Status"):
                conn.execute("UPDATE ORDINE SET status = ? WHERE id_ordin = ?", (new_status, ord_id))
                conn.commit()
                st.success("Status modificat!")
                st.rerun()

    # DELETE
    with col3:
        st.markdown("**Șterge Ordin**")
        if not df_ord.empty:
            del_ord_id = st.selectbox("ID Ordin (Delete)", df_ord['id_ordin'].tolist())
            if st.button("Șterge Ordin"):
                conn.execute("DELETE FROM ORDINE WHERE id_ordin = ?", (del_ord_id,))
                conn.commit()
                st.warning("Ordin șters!")
                st.rerun()

# --- 3. ACTIVE & SECTOARE ---
elif meniu == "Active & Sectoare":
    st.subheader("Catalog Active Financiare")
    df_act = pd.read_sql_query("""
        SELECT a.simbol_ticker, a.denumire_companie, a.tip_activ, s.nume_sector
        FROM ACTIVE a JOIN SECTOARE s ON a.id_sector = s.id_sector
    """, conn)
    st.dataframe(df_act, use_container_width=True)

conn.close()
