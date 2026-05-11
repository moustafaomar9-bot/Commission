import streamlit as st
import pandas as pd
import io

def process_and_analyze_data(file):
    # 1. القاموس المحدث بجميع المنتجات (بما فيها الإضافات الجديدة)
    product_mapping = {
        # منتجات الـ Basic - 1 Year
        'REF18': {'Category': 'Basic', 'Duration': '1Year'},
        'XCV13': {'Category': 'Basic', 'Duration': '1Year'},
        'NXC13': {'Category': 'Basic', 'Duration': '1Year'},
        'YCC13': {'Category': 'Basic', 'Duration': '1Year'},
        'MMX13': {'Category': 'Basic', 'Duration': '1Year'},
        'APT13': {'Category': 'Basic', 'Duration': '1Year'}, # المنتج الجديد
        
        # منتجات الـ Basic - 2 Years
        'XVM25': {'Category': 'Basic', 'Duration': '2Years'},
        'MMX25': {'Category': 'Basic', 'Duration': '2Years'},
        'NCC25': {'Category': 'Basic', 'Duration': '2Years'},
        'YCC25': {'Category': 'Basic', 'Duration': '2Years'},
        'APT25': {'Category': 'Basic', 'Duration': '2Years'}, # المنتج الجديد
        
        # منتجات الـ Basic - 3 Years
        'YCC37': {'Category': 'Basic', 'Duration': '3Years'},
        'NXC37': {'Category': 'Basic', 'Duration': '3Years'},
        'MMX37': {'Category': 'Basic', 'Duration': '3Years'},
        'XVC37': {'Category': 'Basic', 'Duration': '3Years'},
        'APT37': {'Category': 'Basic', 'Duration': '3Years'}, # المنتج الجديد
        
        # منتجات الـ SEC - 1 Year
        'MME13': {'Category': 'SEC', 'Duration': '1Year'},
        'NCS13': {'Category': 'SEC', 'Duration': '1Year'},
        'YCE13': {'Category': 'SEC', 'Duration': '1Year'},
        'XEC13': {'Category': 'SEC', 'Duration': '1Year'},
        'MSE13': {'Category': 'SEC', 'Duration': '1Year'},
        'XEO13': {'Category': 'SEC', 'Duration': '1Year'},
        'APS13': {'Category': 'SEC', 'Duration': '1Year'}  # المنتج الجديد
    }

    # قراءة ملف الإكسيل بجميع الشيتات
    all_sheets = pd.read_excel(file, sheet_name=None, header=None)
    combined_list = []

    for sheet_name, df in all_sheets.items():
        # البحث عن صف العناوين
        header_row_index = None
        for i, row in df.iterrows():
            if "Agent Name" in str(row.values) and "Product Initial" in str(row.values):
                header_row_index = i
                break
        
        if header_row_index is None: continue

        new_header = df.iloc[header_row_index]
        temp_df = df.iloc[header_row_index + 1:].copy()
        temp_df.columns = [str(col).strip() for col in new_header]

        # تنظيف البيانات وتعبئة الفراغات
        temp_df = temp_df.dropna(how='all', axis=0)
        for col in ['Team', 'Agent Name', 'Agent Code']:
            if col in temp_df.columns:
                temp_df[col] = temp_df[col].ffill()

        # استبعاد الإجماليات
        temp_df = temp_df[temp_df['Product Initial'].notna()]
        temp_df = temp_df[~temp_df['Product Initial'].str.contains('Total', case=False, na=False)]
        
        combined_list.append(temp_df)

    if not combined_list: return None

    raw_data = pd.concat(combined_list, ignore_index=True)
    
    # تحويل الأرقام
    for col in ['Total', 'Destroyed']:
        if col in raw_data.columns:
            raw_data[col] = pd.to_numeric(raw_data[col], errors='coerce').fillna(0)

    # تطبيق معادلات الـ DAX
    def apply_logic(row):
        prod = str(row['Product Initial']).strip()
        mapping = product_mapping.get(prod, {'Category': 'Unknown', 'Duration': 'Unknown'})
        val = row['Total']
        
        return pd.Series([
            val if (mapping['Duration'] == '1Year' and mapping['Category'] == 'Basic') else 0, # Total_1Year
            val if mapping['Duration'] == '2Years' else 0,                                     # Total_2Years
            val if mapping['Duration'] == '3Years' else 0,                                     # Total_3Years
            val if mapping['Category'] == 'Basic' else 0,                                      # Total_By_Category
            val if mapping['Category'] == 'SEC' else 0                                        # Total_SEC_Amount
        ])

    raw_data[['T1', 'T2', 'T3', 'TCat', 'TSec']] = raw_data.apply(apply_logic, axis=1)

    # التجميع النهائي لكل موظف
    final_summary = raw_data.groupby(['Agent Code', 'Agent Name']).agg({
        'TCat': 'sum',
        'T1': 'sum',
        'TSec': 'sum',
        'T2': 'sum',
        'T3': 'sum',
        'Destroyed': 'sum'
    }).reset_index()

    final_summary.columns = [
        'Agent Code', 'Agent Name', 'Total_By_Category', 
        'Total_1Year', 'Total_SEC_Amount', 'Total_2Years', 
        'Total_3Years', 'Destroyed'
    ]
    
    return final_summary

# واجهة Streamlit
st.set_page_config(page_title="Commission Processor", layout="wide")
st.title("📊 معالج العمولات المطور")
st.info("تم إضافة المنتجات الجديدة: APT13, APS13, APT25, APT37")

uploaded_file = st.file_uploader("ارفع ملف الإكسيل الخام", type=["xlsx"])

if uploaded_file:
    with st.spinner('جاري معالجة البيانات وتطبيق المعادلات...'):
        result = process_and_analyze_data(uploaded_file)
        if result is not None:
            st.success("تم التجميع بنجاح!")
            st.dataframe(result, use_container_width=True)
            
            # تصدير الملف
            csv = result.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="📥 تحميل النتائج (CSV)",
                data=csv,
                file_name="Final_Commission_Report.csv",
                mime="text/csv"
            )
