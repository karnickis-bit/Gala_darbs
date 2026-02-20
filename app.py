import streamlit as st
import pandas as pd
import plotly.express as px

# Iestatām lapas izkārtojumu
st.set_page_config(page_title="NordTech Dashboard", page_icon="📊", layout="wide")

# ==========================================
# 1. Datu ielāde
# ==========================================
@st.cache_data
def load_data():
    # Ielādējam datus, kurus iepriekš sagatavojām Colab
    df = pd.read_csv("enriched_data.csv")
    df['Date'] = pd.to_datetime(df['Date'])
    return df

try:
    df = load_data()
except FileNotFoundError:
    st.error("Fails 'enriched_data.csv' nav atrasts. Pārliecinies, ka tas ir tajā pašā mapē, kur app.py!")
    st.stop()

st.title("NordTech Vadības Pults 📊")
st.markdown("Interaktīvs pārskats par ieņēmumiem, atgriezumiem un klientu sūdzībām.")

# ==========================================
# 2. Sānjosla (Sidebar) ar filtriem
# ==========================================
st.sidebar.header("Datu Filtri")

# Filtrs 1: Produktu kategorija
categories = st.sidebar.multiselect(
    "Produktu kategorija", 
    options=df['Product_Category'].unique(), 
    default=df['Product_Category'].unique()
)

# Filtrs 2: Laika periods
min_date = df['Date'].min().date()
max_date = df['Date'].max().date()

date_range = st.sidebar.date_input(
    "Laika periods", 
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Pārbaudām, vai izvēlēts derīgs datumu diapazons (abi datumi)
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = date_range[0], max_date

# Filtrējam datus atbilstoši izvēlētajiem filtriem
mask = (
    (df['Product_Category'].isin(categories)) & 
    (df['Date'].dt.date >= start_date) & 
    (df['Date'].dt.date <= end_date)
)
filtered_df = df[mask]

# ==========================================
# 3. KPI Rinda (Galvenie rādītāji)
# ==========================================
total_revenue = filtered_df['Price'].sum()
total_orders = len(filtered_df)
total_returns = filtered_df['Returned'].sum()
return_rate = (total_returns / total_orders) * 100 if total_orders > 0 else 0
total_tickets = filtered_df['Ticket_Count'].sum()

col1, col2, col3 = st.columns(3)
col1.metric("Kopējie ieņēmumi (€)", f"{total_revenue:,.2f} €")
col2.metric("Atgriezumu %", f"{return_rate:.2f}%")
col3.metric("Klientu sūdzības (kopā)", f"{total_tickets}")

st.markdown("---")

# ==========================================
# 4. Vizuāļi (Interaktīvi grafiki)
# ==========================================
col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.subheader("Ieņēmumu Dinamika")
    if not filtered_df.empty:
        daily_revenue = filtered_df.groupby('Date')['Price'].sum().reset_index()
        fig1 = px.line(daily_revenue, x='Date', y='Price', markers=True, color_discrete_sequence=['#2ca02c'])
        fig1.update_layout(xaxis_title="Datums", yaxis_title="Ieņēmumi (€)")
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info("Nav datu izvēlētajam periodam.")

with col_chart2:
    st.subheader("Sūdzības un Atgriezumi pa Kategorijām")
    if not filtered_df.empty:
        cat_stats = filtered_df.groupby('Product_Category').agg(
            Atgriezumi=('Returned', 'sum'),
            Sūdzības=('Ticket_Count', 'sum')
        ).reset_index()
        # Izmantojam barchart, kur var redzēt abas vērtības
        fig2 = px.bar(cat_stats, x='Product_Category', y=['Atgriezumi', 'Sūdzības'], barmode='group')
        fig2.update_layout(xaxis_title="Kategorija", yaxis_title="Skaits", legend_title="Metrika")
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("Nav datu izvēlētajam periodam.")

# ==========================================
# 5. Datu Tabula: Top Problem Cases
# ==========================================
st.subheader("⚠️ Top Problēmprodukti (Pēc sūdzību un atgriezumu skaita)")

if not filtered_df.empty:
    top_problems = filtered_df.groupby('Product_Name').agg(
        Sūdzību_Skaits=('Ticket_Count', 'sum'), 
        Atgriezto_Vienību_Skaits=('Returned', 'sum'), 
        Ieņēmumi_Eur=('Price', 'sum')
    ).reset_index()
    
    # Kārtojam pēc sūdzībām
    top_problems = top_problems.sort_values(by='Sūdzību_Skaits', ascending=False).head(10)
    
    # Formatējam naudu smukākai attēlošanai
    top_problems['Ieņēmumi_Eur'] = top_problems['Ieņēmumi_Eur'].apply(lambda x: f"{x:,.2f} €")
    
    st.dataframe(top_problems, use_container_width=True)
else:
    st.info("Nav datu izvēlētajam periodam.")