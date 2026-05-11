import streamlit as st
import pandas as pd

def process_and_analyze_data(file):
    # 1. تعريف جدول تصنيفات المنتجات (نفس الـ DataTable في Power BI)
    product_mapping = {
        'REF18': {'Category': 'Basic', 'Duration': '1Year'},
        'XCV13': {'Category': 'Basic', 'Duration': '1Year'},
        'NXC13': {'Category': 'Basic', 'Duration': '1Year'},
        'YCC13': {'Category': 'Basic', 'Duration': '1Year'},
        'XVM25': {'Category': 'Basic', 'Duration': '2Years'},
        'MMX13': {'Category': 'Basic', 'Duration': '1Year'},
        'MMX25': {'Category': 'Basic', 'Duration': '2Years'},
        'NCC25': {'Category': 'Basic', 'Duration': '2Years'},
        'YCC25': {'Category': 'Basic', 'Duration': '2Years'},
        'YCC37': {'Category': 'Basic', 'Duration': '3Years'},
        'NXC37': {'Category': 'Basic', 'Duration': '3Years'},
        'MMX37': {'Category': 'Basic', 'Duration': '3Years'},
        'XVC37': {'Category': 'Basic', 'Duration': '3Years'},
        'MME13': {'Category': 'SEC', 'Duration': '1Year'},
        'NCS13': {'Category': 'SEC', 'Duration': '1Year'},
        'YCE13': {'Category': 'SEC', 'Duration': '1Year'},
        'XEC13': {'Category': 'SEC', 'Duration': '1Year'},
        'MSE13': {'Category': 'SEC', 'Duration': '1Year'},
        'XEO13': {'Category': 'SEC', 'Duration': '1Year'}
    }

    all_sheets = pd.read_excel(file, sheet_name=None, header=None)
    combined_list = []

    for sheet_name, df in all_sheets.items():
        # البحث عن سطر العنوان
        header_row_index = None
        for i, row in df.iterrows():
            if "Agent Name" in str(row.values) and "Product Initial" in str(row.values):
                header_row_index = i
                break

        if header_row_index is None: continue

        new_header = df.iloc[header_row_index]
        temp_df = df.iloc[header_row_index + 1:].copy()
        temp_df.columns = [str(col).strip() for col in new_header]

        # تنظيف أولي وتعبئة البيانات الناقصة للأسفل
        temp_df = temp_df.dropna(how='all', axis=0)
        for col in ['Team', 'Agent Name', 'Agent Code']:
            if col in temp_df.columns:
                temp_df[col] = temp_df[col].ffill()

        # استبعاد صفوف الإجماليات والصفوف الفارغة في عمود المنتج
        temp_df = temp_df[temp_df['Product Initial'].notna()]
        temp_df = temp_df[~temp_df['Product Initial'].str.contains('Total', case=False, na=False)]

        combined_list.append(temp_df)

    if not combined_list: return None

    raw_data = pd.concat(combined_list, ignore_index=True)

    # تحويل الأعمدة الرقمية لضمان صحة الحسابات
    cols_to_numeric = ['Total', 'Destroyed', 'New', 'Renewal']
    for col in cols_to_numeric:
        if col in raw_data.columns:
            raw_data[col] = pd.to_numeric(raw_data[col], errors='coerce').fillna(0)

    # 2. تطبيق المعادلات (تطبيق منطق الـ DAX)
    def apply_logic(row):
        prod = str(row['Product Initial']).strip()
        mapping = product_mapping.get(prod, {'Category': 'Unknown', 'Duration': 'Unknown'})

        total_val = row['Total']

        # Total_1Year (Basic & 1Year)
        t1 = total_val if (mapping['Duration'] == '1Year' and mapping['Category'] == 'Basic') else 0

        # Total_2Years
        t2 = total_val if mapping['Duration'] == '2Years' else 0

        # Total_3Years
        t3 = total_val if mapping['Duration'] == '3Years' else 0

        # Total_By_Category (Basic Only)
        t_cat = total_val if mapping['Category'] == 'Basic' else 0

        # Total_SEC_Amount
        t_sec = total_val if mapping['Category'] == 'SEC' else 0

        return pd.Series([t1, t2, t3, t_cat, t_sec])

    raw_data[['T1', 'T2', 'T3', 'TCat', 'TSec']] = raw_data.apply(apply_logic, axis=1)

    # 3. التجميع النهائي (نفس شكل الجدول الذي أرفقته)
    final_summary = raw_data.groupby(['Agent Code', 'Agent Name']).agg({
        'TCat': 'sum',
        'T1': 'sum',
        'TSec': 'sum',
        'T2': 'sum',
        'T3': 'sum',
        'Destroyed': 'sum'
    }).reset_index()

    # تسمية الأعمدة لتطابق طلبك
    final_summary.columns = ['Agent Code', 'Agent Name', 'Total_By_Category', 'Total_1Year', 'Total_SEC_Amount', 'Total_2Years', 'Total_3Years', 'Destroyed']

    return final_summary

# واجهة Streamlit
st.title("📊 محرك معالجة العمولات الذكي")
uploaded_file = st.file_uploader("ارفع شيت الإكسيل (الخام)", type=["xlsx"])

if uploaded_file:
    result = process_and_analyze_data(uploaded_file)
    if result is not None:
        st.success("تم الحساب بناءً على معادلات Power BI بنجاح!")
        st.dataframe(result, use_container_width=True)

        csv = result.to_csv(index=False).encode('utf-8-sig')
        st.download_button("📥 تحميل الجدول النهائي", data=csv, file_name="Agent_Performance_Summary.csv")
