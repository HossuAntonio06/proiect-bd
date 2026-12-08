import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, date

st.set_page_config(page_title="TradeFlex — Platformă Bursieră & Analiză", layout="wide")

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

    CREATE TABLE IF NOT EXISTS COTATII_ZILNICE (
        id_cotatie INTEGER PRIMARY KEY AUTOINCREMENT,
        id_activ INTEGER NOT NULL,
        data_cotatie TEXT NOT NULL,
        pret_deschidere REAL NOT NULL,
        pret_inchidere REAL NOT NULL,
        pret_maxim REAL,
        pret_minim REAL,
        volum INTEGER,
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ)
    );

    CREATE TABLE IF NOT EXISTS UTILIZATORI (
        id_utilizator INTEGER PRIMARY KEY AUTOINCREMENT,
        nume TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        parola_hash TEXT NOT NULL,
        rol TEXT DEFAULT 'INVESTITOR',
        data_inregistrarii TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS PORTOFOLII (
        id_portofoliu INTEGER PRIMARY KEY AUTOINCREMENT,
        id_utilizator INTEGER NOT NULL,
        denumire TEXT NOT NULL,
        moneda TEXT DEFAULT 'USD',
        sold_cash REAL DEFAULT 0 CHECK (sold_cash >= 0),
        data_crearii TEXT DEFAULT CURRENT_TIMESTAMP,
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
        data_plasarii TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (id_portofoliu) REFERENCES PORTOFOLII(id_portofoliu),
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ)
    );

    CREATE TABLE IF NOT EXISTS TRANZACTII (
        id_tranzactie INTEGER PRIMARY KEY AUTOINCREMENT,
        id_ordin INTEGER NOT NULL,
        cantitate_executata INTEGER NOT NULL,
        pret_executie REAL NOT NULL,
        comision REAL DEFAULT 0,
        data_executiei TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (id_ordin) REFERENCES ORDINE(id_ordin)
    );

    CREATE TABLE IF NOT EXISTS POZITII (
        id_pozitie INTEGER PRIMARY KEY AUTOINCREMENT,
        id_portofoliu INTEGER NOT NULL,
        id_activ INTEGER NOT NULL,
        cantitate_totala INTEGER NOT NULL CHECK (cantitate_totala >= 0),
        pret_mediu_achizitie REAL NOT NULL CHECK (pret_mediu_achizitie >= 0),
        FOREIGN KEY (id_portofoliu) REFERENCES PORTOFOLII(id_portofoliu),
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ),
        UNIQUE(id_portofoliu, id_activ)
    );

    CREATE TABLE IF NOT EXISTS DIVIDENDE (
        id_dividend INTEGER PRIMARY KEY AUTOINCREMENT,
        id_activ INTEGER NOT NULL,
        suma_per_actiune REAL NOT NULL CHECK (suma_per_actiune > 0),
        data_ex_dividend TEXT NOT NULL,
        data_platii TEXT NOT NULL,
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ)
    );

    CREATE TABLE IF NOT EXISTS INCASARI_DIVIDENDE (
        id_incasare INTEGER PRIMARY KEY AUTOINCREMENT,
        id_portofoliu INTEGER NOT NULL,
        id_dividend INTEGER NOT NULL,
        suma_totala_incasata REAL NOT NULL,
        data_incasarii TEXT DEFAULT CURRENT_DATE,
        FOREIGN KEY (id_portofoliu) REFERENCES PORTOFOLII(id_portofoliu),
        FOREIGN KEY (id_dividend) REFERENCES DIVIDENDE(id_dividend)
    );

    CREATE TABLE IF NOT EXISTS PREDICTII_IA (
        id_predictie INTEGER PRIMARY KEY AUTOINCREMENT,
        id_activ INTEGER NOT NULL,
        id_portofoliu INTEGER,
        clasa_risc TEXT CHECK (clasa_risc IN ('SCAZUT', 'MEDIU', 'RIDICAT')),
        orizont_zile INTEGER DEFAULT 30,
        pret_estimat REAL,
        directie_trend TEXT CHECK (directie_trend IN ('BULLISH', 'BEARISH', 'NEUTRU')),
        data_generarii TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (id_activ) REFERENCES ACTIVE(id_activ),
        FOREIGN KEY (id_portofoliu) REFERENCES PORTOFOLII(id_portofoliu)
    );
    """)

    if cur.execute("SELECT COUNT(*) FROM SECTOARE").fetchone()[0] == 0:
        cur.executescript("""
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Tehnologie', 'IT, Software, Semi-conductori si Hardware');
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Energie', 'Petrol, gaze naturale si energie regenerabila');
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Finante', 'Banci de investitii si servicii financiare');
        INSERT INTO SECTOARE (nume_sector, descriere) VALUES ('Sanatate', 'Companii farmaceutice si biotehnologie');

        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'AAPL', 'Apple Inc.', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'NVDA', 'NVIDIA Corporation', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (1, 'MSFT', 'Microsoft Corporation', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (2, 'XOM', 'Exxon Mobil Corp.', 'ACTIUNE');
        INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (3, 'SPY', 'SPDR S&P 500 ETF Trust', 'ETF');

        INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES ('Hossu Antonio', 'antonio@tradeflex.ro', '$2a$12$adminhash', 'ADMIN');
        INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES ('Popescu Ion', 'ion.popescu@gmail.com', '$2a$12$user1hash', 'INVESTITOR');
        INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES ('Ionescu Maria', 'maria.ionescu@yahoo.com', '$2a$12$user2hash', 'INVESTITOR');

        INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (1, 'Portofoliu Main Admin', 'USD', 25000.00);
        INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (2, 'Tech Growth 2026', 'USD', 12500.50);
        INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (3, 'Dividende Pasive', 'EUR', 8400.00);

        INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) VALUES (2, 1, 'BUY', 50, 181.00, 'EXECUTAT');
        INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) VALUES (2, 2, 'BUY', 10, 900.00, 'EXECUTAT');
        INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status) VALUES (2, 3, 'BUY', 15, 420.00, 'PLASAT');
        """)

    if cur.execute("SELECT COUNT(*) FROM COTATII_ZILNICE").fetchone()[0] == 0:
        cur.executescript("""
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (1, '2026-03-01', 178.00, 180.50, 181.20, 177.50, 48000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (1, '2026-03-02', 180.50, 182.30, 183.00, 179.80, 52000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (1, '2026-03-03', 182.40, 185.10, 186.00, 181.90, 55000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (2, '2026-03-01', 875.00, 890.00, 895.00, 870.00, 35000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (2, '2026-03-02', 890.00, 912.40, 915.00, 885.50, 38000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (2, '2026-03-03', 915.00, 930.00, 935.00, 910.00, 41000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (3, '2026-03-03', 415.00, 418.20, 420.00, 412.00, 21000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (4, '2026-03-03', 112.00, 114.50, 115.00, 111.50, 18000000);
        INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum) VALUES (5, '2026-03-03', 510.00, 514.80, 516.00, 509.00, 62000000);
        """)

    if cur.execute("SELECT COUNT(*) FROM POZITII").fetchone()[0] == 0:
        cur.executescript("""
        INSERT INTO TRANZACTII (id_ordin, cantitate_executata, pret_executie, comision) VALUES (1, 50, 180.80, 5.00);
        INSERT INTO TRANZACTII (id_ordin, cantitate_executata, pret_executie, comision) VALUES (2, 10, 895.00, 12.50);

        INSERT INTO POZITII (id_portofoliu, id_activ, cantitate_totala, pret_mediu_achizitie) VALUES (2, 1, 50, 180.80);
        INSERT INTO POZITII (id_portofoliu, id_activ, cantitate_totala, pret_mediu_achizitie) VALUES (2, 2, 10, 895.00);

        INSERT INTO DIVIDENDE (id_activ, suma_per_actiune, data_ex_dividend, data_platii) VALUES (1, 0.25, '2026-02-10', '2026-02-25');
        INSERT INTO INCASARI_DIVIDENDE (id_portofoliu, id_dividend, suma_totala_incasata) VALUES (2, 1, 12.50);

        INSERT INTO PREDICTII_IA (id_activ, id_portofoliu, clasa_risc, orizont_zile, pret_estimat, directie_trend) VALUES (2, 2, 'MEDIU', 30, 980.00, 'BULLISH');
        INSERT INTO PREDICTII_IA (id_activ, id_portofoliu, clasa_risc, orizont_zile, pret_estimat, directie_trend) VALUES (1, 2, 'SCAZUT', 60, 195.00, 'BULLISH');
        INSERT INTO PREDICTII_IA (id_activ, id_portofoliu, clasa_risc, orizont_zile, pret_estimat, directie_trend) VALUES (4, 1, 'RIDICAT', 15, 108.00, 'BEARISH');
        """)

    conn.commit()
    conn.close()

def executa_ordin(conn, id_ordin, pret_piata=None):
    cur = conn.cursor()
    ordin = cur.execute("""
        SELECT id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status
        FROM ORDINE WHERE id_ordin = ?
    """, (id_ordin,)).fetchone()

    if not ordin:
        return False, "Ordinul nu a fost găsit."
    id_port, id_act, tip, cant, pret_lim, status = ordin
    if status != "PLASAT":
        return False, f"Ordinul este deja în starea {status}."

    pret_exec = pret_piata if pret_piata else pret_lim
    valoare_bruta = cant * pret_exec
    comision = round(max(1.50, valoare_bruta * 0.001), 2)

    cash = cur.execute("SELECT sold_cash FROM PORTOFOLII WHERE id_portofoliu = ?", (id_port,)).fetchone()[0]
    poz = cur.execute("SELECT id_pozitie, cantitate_totala, pret_mediu_achizitie FROM POZITII WHERE id_portofoliu = ? AND id_activ = ?", (id_port, id_act)).fetchone()

    if tip == "BUY":
        cost_total = valoare_bruta + comision
        if cash < cost_total:
            return False, f"Fonduri insuficiente! Necesar: {cost_total:.2f}, Disponibil: {cash:.2f}"
        cur.execute("UPDATE PORTOFOLII SET sold_cash = ROUND(sold_cash - ?, 2) WHERE id_portofoliu = ?", (cost_total, id_port))
        if poz:
            id_poz, cant_veche, pmp_vechi = poz
            cant_noua = cant_veche + cant
            pmp_nou = round(((cant_veche * pmp_vechi) + valoare_bruta) / cant_noua, 2)
            cur.execute("UPDATE POZITII SET cantitate_totala = ?, pret_mediu_achizitie = ? WHERE id_pozitie = ?", (cant_noua, pmp_nou, id_poz))
        else:
            cur.execute("INSERT INTO POZITII (id_portofoliu, id_activ, cantitate_totala, pret_mediu_achizitie) VALUES (?, ?, ?, ?)", (id_port, id_act, cant, pret_exec))
    else:
        if not poz or poz[1] < cant:
            detinut = poz[1] if poz else 0
            return False, f"Cantitate insuficientă în portofoliu! Deținut: {detinut}, Solicitat: {cant}"
        incasare_neta = valoare_bruta - comision
        cur.execute("UPDATE PORTOFOLII SET sold_cash = ROUND(sold_cash + ?, 2) WHERE id_portofoliu = ?", (incasare_neta, id_port))
        cant_ramasa = poz[1] - cant
        if cant_ramasa == 0:
            cur.execute("DELETE FROM POZITII WHERE id_pozitie = ?", (poz[0],))
        else:
            cur.execute("UPDATE POZITII SET cantitate_totala = ? WHERE id_pozitie = ?", (cant_ramasa, poz[0]))

    cur.execute("UPDATE ORDINE SET status = 'EXECUTAT' WHERE id_ordin = ?", (id_ordin,))
    cur.execute("INSERT INTO TRANZACTII (id_ordin, cantitate_executata, pret_executie, comision) VALUES (?, ?, ?, ?)", (id_ordin, cant, pret_exec, comision))
    conn.commit()
    return True, f"Ordin #{id_ordin} executat cu succes! Comision aplicat: {comision} USD."

init_db()
conn = get_connection()

st.sidebar.title("TradeFlex v2.0")
st.sidebar.caption("Sistem Gestiune Portofolii & Analiză")
meniu = st.sidebar.radio("Navigare Module", [
    "1. Dashboard & Analiză P&L",
    "2. Tranzacționare & Execuție Ordine",
    "3. Portofolii & Utilizatori (CRUD)",
    "4. Piață, Active & Cotații",
    "5. Dividende & Predicții IA",
    "6. Consolă Interogări SQL Live"
])

if meniu == "1. Dashboard & Analiză P&L":
    st.title("Dashboard Financiar & Performanță Portofolii")

    portofolii = pd.read_sql_query("""
        SELECT p.id_portofoliu, p.denumire || ' (' || u.nume || ')' AS label, p.denumire, p.moneda, p.sold_cash
        FROM PORTOFOLII p JOIN UTILIZATORI u ON p.id_utilizator = u.id_utilizator
    """, conn)

    sel_label = st.selectbox("Selectează Portofoliul pentru Analiză:", ["Toate Portofoliile"] + portofolii["label"].tolist())

    where_clause = ""
    if sel_label != "Toate Portofoliile":
        p_id = int(portofolii.loc[portofolii["label"] == sel_label, "id_portofoliu"].values[0])
        where_clause = f"WHERE p.id_portofoliu = {p_id}"

    cash_df = pd.read_sql_query(f"SELECT COALESCE(SUM(sold_cash), 0) AS cash FROM PORTOFOLII p {where_clause}", conn)
    cash_total = float(cash_df["cash"].iloc[0])

    poz_df = pd.read_sql_query(f"""
        SELECT p.denumire AS Portofoliu, a.simbol_ticker AS Ticker, a.denumire_companie AS Companie,
               s.nume_sector AS Sector, pz.cantitate_totala AS Cantitate,
               pz.pret_mediu_achizitie AS PMP,
               COALESCE((SELECT c.pret_inchidere FROM COTATII_ZILNICE c WHERE c.id_activ = a.id_activ ORDER BY c.data_cotatie DESC LIMIT 1), pz.pret_mediu_achizitie) AS Pret_Curent
        FROM POZITII pz
        JOIN PORTOFOLII p ON pz.id_portofoliu = p.id_portofoliu
        JOIN ACTIVE a ON pz.id_activ = a.id_activ
        JOIN SECTOARE s ON a.id_sector = s.id_sector
        {where_clause}
    """, conn)

    if not poz_df.empty:
        poz_df["Valoare_Investita"] = (poz_df["Cantitate"] * poz_df["PMP"]).round(2)
        poz_df["Valoare_Curenta"] = (poz_df["Cantitate"] * poz_df["Pret_Curent"]).round(2)
        poz_df["Profit_Pierdere"] = (poz_df["Valoare_Curenta"] - poz_df["Valoare_Investita"]).round(2)
        poz_df["Randament_%"] = ((poz_df["Profit_Pierdere"] / poz_df["Valoare_Investita"]) * 100).round(2)

        val_inv = float(poz_df["Valoare_Investita"].sum())
        val_cur = float(poz_df["Valoare_Curenta"].sum())
        pnl = float(poz_df["Profit_Pierdere"].sum())
    else:
        val_inv, val_cur, pnl = 0.0, 0.0, 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Lichidități (Cash)", f"${cash_total:,.2f}")
    c2.metric("Valoare Investită", f"${val_inv:,.2f}")
    c3.metric("Valoare Curentă Active", f"${val_cur:,.2f}")
    c4.metric("Profit / Pierdere (P&L)", f"${pnl:,.2f}", delta=f"{(pnl/val_inv*100 if val_inv>0 else 0):.2f}%")

    st.subheader("Poziții Curente în Portofoliu (Dețineri Consolidate)")
    if not poz_df.empty:
        st.dataframe(poz_df, use_container_width=True)
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            st.markdown("**Alocare Valorică pe Sectoare Economice**")
            sector_chart = poz_df.groupby("Sector")["Valoare_Curenta"].sum()
            st.bar_chart(sector_chart)
        with col_g2:
            st.markdown("**Alocare Valorică pe Active (Ticker)**")
            ticker_chart = poz_df.groupby("Ticker")["Valoare_Curenta"].sum()
            st.bar_chart(ticker_chart)
    else:
        st.info("Nu există poziții active pentru selecția curentă.")

elif meniu == "2. Tranzacționare & Execuție Ordine":
    st.title("Modul Tranzacționare — Ordine & Execuție Automată")

    col_form, col_exec = st.columns(2)

    with col_form:
        st.subheader("Plasare Ordin Nou (BUY / SELL)")
        ports = pd.read_sql_query("SELECT id_portofoliu, denumire, sold_cash FROM PORTOFOLII", conn)
        acts = pd.read_sql_query("""
            SELECT a.id_activ, a.simbol_ticker, a.denumire_companie,
                   COALESCE((SELECT c.pret_inchidere FROM COTATII_ZILNICE c WHERE c.id_activ = a.id_activ ORDER BY c.data_cotatie DESC LIMIT 1), 100.0) AS ultimul_pret
            FROM ACTIVE a
        """, conn)

        p_labels = [f"{r['denumire']} (Cash: ${r['sold_cash']:.2f})" for _, r in ports.iterrows()]
        p_map = dict(zip(p_labels, ports["id_portofoliu"]))

        a_labels = [f"{r['simbol_ticker']} - {r['denumire_companie']} (${r['ultimul_pret']:.2f})" for _, r in acts.iterrows()]
        a_map = dict(zip(a_labels, acts["id_activ"]))
        a_price_map = dict(zip(acts["id_activ"], acts["ultimul_pret"]))

        sel_p = st.selectbox("Portofoliu", p_labels)
        sel_a = st.selectbox("Activ Financiar", a_labels)
        tip_ord = st.radio("Tip Ordin", ["BUY", "SELL"], horizontal=True)
        cant = st.number_input("Cantitate", min_value=1, value=10)
        default_p = float(a_price_map[a_map[sel_a]])
        pret_lim = st.number_input("Preț Limită ($)", min_value=0.01, value=default_p)
        exec_imediat = st.checkbox("Execută ordinul imediat la prețul pieței (actualizează Cash & Poziții)", value=True)

        if st.button("Trimite Ordin"):
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status)
                VALUES (?, ?, ?, ?, ?, 'PLASAT')
            """, (p_map[sel_p], a_map[sel_a], tip_ord, cant, pret_lim))
            new_id = cur.lastrowid
            conn.commit()
            if exec_imediat:
                ok, msg = executa_ordin(conn, new_id, pret_lim)
                if ok:
                    st.success(msg)
                else:
                    st.error(f"Ordin plasat (#{new_id}), dar neexecutat: {msg}")
            else:
                st.success(f"Ordin #{new_id} plasat în așteptare (PLASAT)!")
            st.rerun()

    with col_exec:
        st.subheader("Procesare Ordine în Așteptare (PLASAT)")
        ordine_plasate = pd.read_sql_query("""
            SELECT o.id_ordin, p.denumire AS Portofoliu, a.simbol_ticker AS Activ, o.tip_ordin,
                   o.cantitate_solicitata AS Cantitate, o.pret_limita AS Pret_Limita
            FROM ORDINE o
            JOIN PORTOFOLII p ON o.id_portofoliu = p.id_portofoliu
            JOIN ACTIVE a ON o.id_activ = a.id_activ
            WHERE o.status = 'PLASAT'
        """, conn)
        if not ordine_plasate.empty:
            st.dataframe(ordine_plasate, use_container_width=True)
            sel_ord_id = st.selectbox("Selectează ID Ordin de procesat", ordine_plasate["id_ordin"].tolist())
            c_b1, c_b2, c_b3 = st.columns(3)
            if c_b1.button("Execută Ordin"):
                ok, msg = executa_ordin(conn, sel_ord_id)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
            if c_b2.button("Anulează Ordin"):
                conn.execute("UPDATE ORDINE SET status = 'ANULAT' WHERE id_ordin = ?", (sel_ord_id,))
                conn.commit()
                st.warning(f"Ordinul #{sel_ord_id} a fost anulat.")
                st.rerun()
            if c_b3.button("Șterge Ordin"):
                conn.execute("DELETE FROM ORDINE WHERE id_ordin = ?", (sel_ord_id,))
                conn.commit()
                st.info(f"Ordinul #{sel_ord_id} a fost șters.")
                st.rerun()
        else:
            st.info("Nu există ordine în așteptare (PLASAT).")

    st.divider()
    t1, t2 = st.tabs(["Registru Complet Ordine", "Istoric Tranzacții Executate & Comisioane"])
    with t1:
        st.dataframe(pd.read_sql_query("""
            SELECT o.id_ordin, p.denumire AS Portofoliu, a.simbol_ticker AS Ticker, o.tip_ordin,
                   o.cantitate_solicitata, o.pret_limita, o.status, o.data_plasarii
            FROM ORDINE o
            JOIN PORTOFOLII p ON o.id_portofoliu = p.id_portofoliu
            JOIN ACTIVE a ON o.id_activ = a.id_activ
            ORDER BY o.id_ordin DESC
        """, conn), use_container_width=True)
    with t2:
        st.dataframe(pd.read_sql_query("""
            SELECT t.id_tranzactie, t.id_ordin, p.denumire AS Portofoliu, a.simbol_ticker AS Ticker,
                   o.tip_ordin, t.cantitate_executata, t.pret_executie,
                   ROUND(t.cantitate_executata * t.pret_executie, 2) AS Valoare_Bruta,
                   t.comision, t.data_executiei
            FROM TRANZACTII t
            JOIN ORDINE o ON t.id_ordin = o.id_ordin
            JOIN PORTOFOLII p ON o.id_portofoliu = p.id_portofoliu
            JOIN ACTIVE a ON o.id_activ = a.id_activ
            ORDER BY t.id_tranzactie DESC
        """, conn), use_container_width=True)

elif meniu == "3. Portofolii & Utilizatori (CRUD)":
    st.title("Administrare Portofolii și Conturi Investitori")
    tab_p, tab_u = st.tabs(["Gestiune Portofolii", "Gestiune Utilizatori"])

    with tab_p:
        df_port = pd.read_sql_query("""
            SELECT p.id_portofoliu, u.nume AS Investitor, p.denumire AS Portofoliu,
                   p.moneda, p.sold_cash, p.data_crearii
            FROM PORTOFOLII p JOIN UTILIZATORI u ON p.id_utilizator = u.id_utilizator
        """, conn)
        st.dataframe(df_port, use_container_width=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Creare Portofoliu Nou**")
            users = pd.read_sql_query("SELECT id_utilizator, nume FROM UTILIZATORI", conn)
            u_map = dict(zip(users["nume"], users["id_utilizator"]))
            sel_u = st.selectbox("Proprietar", list(u_map.keys()))
            nume_p = st.text_input("Denumire Portofoliu")
            moneda = st.selectbox("Monedă", ["USD", "EUR", "RON"])
            sold_init = st.number_input("Depunere Inițială", min_value=0.0, value=10000.0)
            if st.button("Adaugă Portofoliu"):
                if nume_p:
                    conn.execute("INSERT INTO PORTOFOLII (id_utilizator, denumire, moneda, sold_cash) VALUES (?, ?, ?, ?)",
                                 (u_map[sel_u], nume_p, moneda, sold_init))
                    conn.commit()
                    st.success("Portofoliu creat!")
                    st.rerun()
        with c2:
            st.markdown("**Alimentare / Retragere Cash**")
            if not df_port.empty:
                pid_upd = st.selectbox("ID Portofoliu", df_port["id_portofoliu"].tolist())
                suma_op = st.number_input("Sumă (+/-)", value=2500.0)
                if st.button("Actualizează Balanța"):
                    cur_cash = float(df_port.loc[df_port["id_portofoliu"] == pid_upd, "sold_cash"].values[0])
                    if cur_cash + suma_op < 0:
                        st.error("Soldul nu poate deveni negativ!")
                    else:
                        conn.execute("UPDATE PORTOFOLII SET sold_cash = ROUND(sold_cash + ?, 2) WHERE id_portofoliu = ?", (suma_op, pid_upd))
                        conn.commit()
                        st.success("Sold actualizat!")
                        st.rerun()
        with c3:
            st.markdown("**Ștergere Portofoliu**")
            if not df_port.empty:
                pid_del = st.selectbox("ID Portofoliu de șters", df_port["id_portofoliu"].tolist())
                if st.button("Șterge Portofoliu"):
                    try:
                        conn.execute("DELETE FROM PORTOFOLII WHERE id_portofoliu = ?", (pid_del,))
                        conn.commit()
                        st.warning("Portofoliu șters!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Nu se poate șterge: portofoliul are ordine sau poziții asociate!")

    with tab_u:
        df_users = pd.read_sql_query("SELECT id_utilizator, nume, email, rol, data_inregistrarii FROM UTILIZATORI", conn)
        st.dataframe(df_users, use_container_width=True)
        cu1, cu2 = st.columns(2)
        with cu1:
            st.markdown("**Înregistrare Utilizator Nou**")
            u_nume = st.text_input("Nume Complet")
            u_email = st.text_input("Email")
            u_rol = st.selectbox("Rol", ["INVESTITOR", "ADMIN"])
            if st.button("Creează Cont"):
                if u_nume and u_email:
                    try:
                        conn.execute("INSERT INTO UTILIZATORI (nume, email, parola_hash, rol) VALUES (?, ?, '$2a$12$newhash', ?)",
                                     (u_nume, u_email, u_rol))
                        conn.commit()
                        st.success("Utilizator adăugat!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Adresa de email există deja!")

elif meniu == "4. Piață, Active & Cotații":
    st.title("Catalog Active Financiare & Serii Temporale Cotații")

    df_act = pd.read_sql_query("""
        SELECT a.id_activ, a.simbol_ticker AS Ticker, a.denumire_companie AS Companie,
               a.tip_activ AS Tip, s.nume_sector AS Sector
        FROM ACTIVE a JOIN SECTOARE s ON a.id_sector = s.id_sector
    """, conn)
    st.dataframe(df_act, use_container_width=True)

    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Adaugă Activ Nou în Catalog")
        sectoare = pd.read_sql_query("SELECT id_sector, nume_sector FROM SECTOARE", conn)
        s_map = dict(zip(sectoare["nume_sector"], sectoare["id_sector"]))
        sel_sec = st.selectbox("Sector Economic", list(s_map.keys()))
        ticker = st.text_input("Simbol Ticker (ex: TSLA)").upper()
        comp = st.text_input("Denumire Companie")
        tip_a = st.selectbox("Tip Activ", ["ACTIUNE", "ETF", "OBLIGATIUNE"])
        if st.button("Adaugă Activ"):
            if ticker and comp:
                try:
                    conn.execute("INSERT INTO ACTIVE (id_sector, simbol_ticker, denumire_companie, tip_activ) VALUES (?, ?, ?, ?)",
                                 (s_map[sel_sec], ticker, comp, tip_a))
                    conn.commit()
                    st.success(f"Activul {ticker} a fost listat!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Acest ticker există deja!")

    with c_right:
        st.subheader("Înregistrează Cotație Zilnică Nouă")
        a_map = dict(zip(df_act["Ticker"], df_act["id_activ"]))
        sel_t = st.selectbox("Activ", list(a_map.keys()))
        data_c = st.date_input("Data Cotației", value=date.today())
        p_desch = st.number_input("Preț Deschidere", min_value=0.01, value=185.0)
        p_inch = st.number_input("Preț Închidere", min_value=0.01, value=188.5)
        vol = st.number_input("Volum Tranzacționat", min_value=1, value=45000000)
        if st.button("Salvează Cotație"):
            conn.execute("""
                INSERT INTO COTATII_ZILNICE (id_activ, data_cotatie, pret_deschidere, pret_inchidere, pret_maxim, pret_minim, volum)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (a_map[sel_t], str(data_c), p_desch, p_inch, max(p_desch, p_inch), min(p_desch, p_inch), vol))
            conn.commit()
            st.success("Cotație înregistrată!")
            st.rerun()

    st.subheader("Evoluție Istorică Preț Închidere")
    ticker_grafic = st.selectbox("Alege activul pentru grafic:", df_act["Ticker"].tolist())
    id_a_grafic = int(df_act.loc[df_act["Ticker"] == ticker_grafic, "id_activ"].values[0])
    cot_df = pd.read_sql_query(f"""
        SELECT data_cotatie AS Data, pret_deschidere AS Deschidere, pret_inchidere AS Inchidere, volum AS Volum
        FROM COTATII_ZILNICE WHERE id_activ = {id_a_grafic} ORDER BY data_cotatie ASC
    """, conn)
    if not cot_df.empty:
        st.line_chart(cot_df.set_index("Data")[["Deschidere", "Inchidere"]])
        st.dataframe(cot_df, use_container_width=True)

elif meniu == "5. Dividende & Predicții IA":
    st.title("Distribuire Dividende & Prognoze Inteligență Artificială")
    tab_div, tab_ia = st.tabs(["Dividende & Încasări", "Predicții Modul IA"])

    with tab_div:
        cd1, cd2 = st.columns(2)
        with cd1:
            st.subheader("Anunță & Distribuie Dividend Nou")
            acts = pd.read_sql_query("SELECT id_activ, simbol_ticker FROM ACTIVE", conn)
            am = dict(zip(acts["simbol_ticker"], acts["id_activ"]))
            t_div = st.selectbox("Companie Plătitoare", list(am.keys()))
            suma_act = st.number_input("Sumă per Acțiune ($)", min_value=0.01, value=0.50)
            if st.button("Distribuie Dividend către Deținători"):
                cur = conn.cursor()
                azi = str(date.today())
                cur.execute("INSERT INTO DIVIDENDE (id_activ, suma_per_actiune, data_ex_dividend, data_platii) VALUES (?, ?, ?, ?)",
                            (am[t_div], suma_act, azi, azi))
                div_id = cur.lastrowid
                eligibili = cur.execute("SELECT id_portofoliu, cantitate_totala FROM POZITII WHERE id_activ = ? AND cantitate_totala > 0", (am[t_div],)).fetchall()
                count_p = 0
                for pid, cant in eligibili:
                    total_inc = round(cant * suma_act, 2)
                    cur.execute("INSERT INTO INCASARI_DIVIDENDE (id_portofoliu, id_dividend, suma_totala_incasata, data_incasarii) VALUES (?, ?, ?, ?)",
                                (pid, div_id, total_inc, azi))
                    cur.execute("UPDATE PORTOFOLII SET sold_cash = ROUND(sold_cash + ?, 2) WHERE id_portofoliu = ?", (total_inc, pid))
                    count_p += 1
                conn.commit()
                st.success(f"Dividend distribuit către {count_p} portofolii eligibile!")
                st.rerun()

        with cd2:
            st.subheader("Istoric Încasări Dividende")
            st.dataframe(pd.read_sql_query("""
                SELECT i.id_incasare, p.denumire AS Portofoliu, a.simbol_ticker AS Activ,
                       d.suma_per_actiune, i.suma_totala_incasata AS Total_Incasat, i.data_incasarii
                FROM INCASARI_DIVIDENDE i
                JOIN PORTOFOLII p ON i.id_portofoliu = p.id_portofoliu
                JOIN DIVIDENDE d ON i.id_dividend = d.id_dividend
                JOIN ACTIVE a ON d.id_activ = a.id_activ
                ORDER BY i.id_incasare DESC
            """, conn), use_container_width=True)

    with tab_ia:
        st.subheader("Generator Prognoze IA (Regresie Liniară & Volatilitate)")
        col_ia1, col_ia2 = st.columns([1, 2])

        with col_ia1:
            acts_ia = pd.read_sql_query("SELECT id_activ, simbol_ticker, denumire_companie FROM ACTIVE", conn)
            ports_ia = pd.read_sql_query("SELECT id_portofoliu, denumire FROM PORTOFOLII", conn)

            act_map_ia = {f"{r['simbol_ticker']} - {r['denumire_companie']}": r['id_activ'] for _, r in acts_ia.iterrows()}
            port_map_ia = {r['denumire']: r['id_portofoliu'] for _, r in ports_ia.iterrows()}

            sel_act_ia = st.selectbox("Activ analizat", list(act_map_ia.keys()))
            sel_port_ia = st.selectbox("Portofoliu țintă", list(port_map_ia.keys()))
            orizont = st.selectbox("Orizont predicție (zile)", [15, 30, 60], index=1)

            if st.button("Generează și Salvează Predicția IA"):
                id_a = act_map_ia[sel_act_ia]
                id_p = port_map_ia[sel_port_ia]

                istoric = pd.read_sql_query(
                    "SELECT pret_inchidere FROM COTATII_ZILNICE WHERE id_activ = ? ORDER BY data_cotatie ASC",
                    conn, params=(id_a,)
                )

                if len(istoric) >= 2:
                    preturi = istoric["pret_inchidere"].values
                    p_curent = float(preturi[-1])
                    panta = (preturi[-1] - preturi[0]) / max(1, len(preturi) - 1)
                    pret_estimat = round(max(1.0, p_curent + panta * (orizont * 0.25)), 2)

                    randamente = pd.Series(preturi).pct_change().dropna()
                    volatilitate = float(randamente.std() * 100) if len(randamente) > 0 else 1.5

                    if volatilitate < 1.5:
                        risc = "SCAZUT"
                    elif volatilitate <= 3.5:
                        risc = "MEDIU"
                    else:
                        risc = "RIDICAT"

                    var_pct = ((pret_estimat - p_curent) / p_curent) * 100
                    if var_pct > 2.0:
                        trend = "BULLISH"
                    elif var_pct < -2.0:
                        trend = "BEARISH"
                    else:
                        trend = "NEUTRU"
                else:
                    p_curent = float(istoric["pret_inchidere"].iloc[0]) if len(istoric) == 1 else 100.0
                    pret_estimat = round(p_curent * 1.03, 2)
                    risc = "MEDIU"
                    trend = "BULLISH"

                conn.execute("""
                    INSERT INTO PREDICTII_IA (id_activ, id_portofoliu, clasa_risc, orizont_zile, pret_estimat, directie_trend)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (id_a, id_p, risc, orizont, pret_estimat, trend))
                conn.commit()
                st.success(f"Predicție generată: {trend} | Preț estimat: ${pret_estimat} | Risc: {risc}")
                st.rerun()

        with col_ia2:
            st.markdown("**Istoric Predicții Salvate în Baza de Date (`PREDICTII_IA`)**")
            st.dataframe(pd.read_sql_query("""
                SELECT pr.id_predictie, a.simbol_ticker AS Activ, p.denumire AS Portofoliu,
                       pr.clasa_risc AS Risc, pr.orizont_zile AS Orizont_Zile,
                       pr.pret_estimat AS Pret_Estimat, pr.directie_trend AS Trend, pr.data_generarii
                FROM PREDICTII_IA pr
                JOIN ACTIVE a ON pr.id_activ = a.id_activ
                LEFT JOIN PORTOFOLII p ON pr.id_portofoliu = p.id_portofoliu
                ORDER BY pr.id_predictie DESC
            """, conn), use_container_width=True)

elif meniu == "6. Consolă Interogări SQL Live":
    st.title("Consolă Interogări SQL (Validare Interogări Documentație)")

    interogari_predefinite = {
        "Q3: Active și Sectoare (INNER JOIN)": "SELECT a.simbol_ticker, a.denumire_companie, s.nume_sector FROM ACTIVE a INNER JOIN SECTOARE s ON a.id_sector = s.id_sector ORDER BY s.nume_sector;",
        "Q6: Valoare brută și comision tranzacții": "SELECT t.id_tranzactie, a.simbol_ticker, o.tip_ordin, t.cantitate_executata, t.pret_executie, ROUND(t.cantitate_executata * t.pret_executie, 2) AS valoare_bruta, t.comision FROM TRANZACTII t JOIN ORDINE o ON t.id_ordin = o.id_ordin JOIN ACTIVE a ON o.id_activ = a.id_activ;",
        "Q7: Număr active per sector (LEFT JOIN + GROUP BY)": "SELECT s.nume_sector, COUNT(a.id_activ) AS numar_active FROM SECTOARE s LEFT JOIN ACTIVE a ON s.id_sector = a.id_sector GROUP BY s.nume_sector ORDER BY numar_active DESC;",
        "Q8: Valoare investită per portofoliu": "SELECT p.denumire AS portofoliu, COUNT(pz.id_activ) AS nr_companii, ROUND(SUM(pz.cantitate_totala * pz.pret_mediu_achizitie), 2) AS valoare_investita FROM PORTOFOLII p JOIN POZITII pz ON p.id_portofoliu = pz.id_portofoliu GROUP BY p.denumire;",
        "Q12: Investitori cu predicții IA BULLISH (Subinterogare)": "SELECT nume, email FROM UTILIZATORI WHERE id_utilizator IN (SELECT p.id_utilizator FROM PORTOFOLII p JOIN PREDICTII_IA pr ON p.id_portofoliu = pr.id_portofoliu WHERE pr.directie_trend = 'BULLISH');",
        "Q15: Total dividende încasate per portofoliu": "SELECT p.denumire AS portofoliu, SUM(inc.suma_totala_incasata) AS total_dividende FROM PORTOFOLII p JOIN INCASARI_DIVIDENDE inc ON p.id_portofoliu = inc.id_portofoliu GROUP BY p.denumire;"
    }

    alegere = st.selectbox("Alege o interogare din proiect:", list(interogari_predefinite.keys()))
    sql_query = st.text_area("Cod SQL:", value=interogari_predefinite[alegere], height=120)

    if st.button("Execută Interogarea SQL"):
        try:
            rezultat = pd.read_sql_query(sql_query, conn)
            st.success(f"Interogare executată cu succes! ({len(rezultat)} rânduri returnate)")
            st.dataframe(rezultat, use_container_width=True)
        except Exception as e:
            st.error(f"Eroare SQL: {e}")

conn.close()
