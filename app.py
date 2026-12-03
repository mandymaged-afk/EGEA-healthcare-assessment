import streamlit as st
import pandas as pd
from pypdf import PdfReader
from docx import Document
import google.generativeai as genai
import json
import io

st.set_page_config(page_title="مقيّم جائزة التميز الحكومي - صحي 2026", layout="wide")

st.title("🏥 نظام الفرز الآلي - جائزة المؤسسة الحكومية المتميزة (القطاع الصحي 2026)")
st.markdown("ارفع ملف التقديم (PDF أو Word) للحصول على نقاط القوة وفرص التحسين مجاناً بالكامل.")

def extract_text(file):
    text = ""
    if file.name.endswith('.pdf'):
        reader = PdfReader(file)
        for page in reader.pages:
            if page.extract_text():
                text += page.extract_text() + "\n"
    elif file.name.endswith('.docx'):
        doc = Document(file)
        for para in doc.paragraphs:
            text += para.text + "\n"
    return text

def assess_submission(text, api_key):
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = """
    أنت خبير تقييم أول في جائزة مصر للتميز الحكومي - نسخة القطاع الصحي 2026.
    قم بتحليل النص المرفق واستخراج نقاط القوة وفرص التحسين للمعايير الثلاثة الرئيسية:
    1. تحقيق الرؤية (رؤية مصر 2030، المهام الرئيسية، خدمات السبع نجوم، الحكومة الذكية). تأكد من البحث عن مؤشرات الأداء الصحية (A1 إلى A20) مثل وفيات الأطفال، التهاب الكبد B، السمنة.
    2. الابتكار (استشراف المستقبل، إدارة الابتكار).
    3. الممكنات (رأس المال البشري، الموارد، الحوكمة، إدارة المخاطر).
    
    أخرج النتيجة بتنسيق JSON صارم (بدون أي نصوص إضافية) بهذا الشكل:
    {
        "المحور الأول: تحقيق الرؤية": {
            "نقاط القوة": ["..."],
            "فرص التحسين": ["..."]
        },
        "المحور الثاني: الابتكار": {
            "نقاط القوة": ["..."],
            "فرص التحسين": ["..."]
        },
        "المحور الثالث: الممكنات": {
            "نقاط القوة": ["..."],
            "فرص التحسين": ["..."]
        }
    }
    
    النص:
    """ + text[:60000]
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(response_mime_type="application/json")
        )
        return json.loads(response.text)
    except Exception as e:
        return {"خطأ": {"نقاط القوة": [str(e)], "فرص التحسين": ["تأكد من أن الملف يحتوي على نص قابل للقراءة وليس صوراً."]}}

with st.sidebar:
    st.header("الإعدادات")
    api_key_input = st.text_input("أدخل Google Gemini API Key (مجاني):", type="password")
    st.info("يمكنك الحصول على المفتاح مجاناً من Google AI Studio.")

uploaded_file = st.file_uploader("قم برفع ملف التقديم هنا (PDF أو DOCX)", type=["pdf", "docx"])

if uploaded_file is not None:
    if st.button("🚀 بدء التقييم المجاني"):
        if not api_key_input:
            st.error("يرجى إدخال مفتاح API المجاني.")
        else:
            with st.spinner("جاري استخراج النص..."):
                text = extract_text(uploaded_file)
            
            if len(text) < 500:
                st.warning("الملف يحتوي على نص قليل جداً (قد يكون صوراً).")
            else:
                with st.spinner("جاري التحليل بواسطة الذكاء الاصطناعي..."):
                    results = assess_submission(text, api_key_input)
                    
                    st.success("✅ تم التقييم بنجاح!")
                    
                    for axis, data in results.items():
                        if axis == "خطأ":
                            st.error(data["نقاط القوة"][0])
                            continue
                        with st.expander(f"📌 {axis}", expanded=True):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("### 🟢 نقاط القوة")
                                for strength in data.get("نقاط القوة", []):
                                    st.write(f"- {strength}")
                            with col2:
                                st.markdown("### 🔴 فرص التحسين")
                                for ofi in data.get("فرص التحسين", []):
                                    st.write(f"- {ofi}")
                    
                    excel_data = [{"المحور": axis, "نقاط القوة": "\n".join(data.get("نقاط القوة", [])), "فرص التحسين": "\n".join(data.get("فرص التحسين", []))} for axis, data in results.items() if axis != "خطأ"]
                    df = pd.DataFrame(excel_data)
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='openpyxl') as writer:
                        df.to_excel(writer, index=False, sheet_name='تقييم')
                    
                    st.download_button(
                        label="📥 تحميل التقرير (Excel)",
                        data=output.getvalue(),
                        file_name=f"تقييم_{uploaded_file.name}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
