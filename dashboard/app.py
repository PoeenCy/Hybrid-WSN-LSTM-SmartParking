import streamlit as st
import pandas as pd
import plotly.express as px
import os

st.set_page_config(page_title="Smart Parking Dashboard", layout="wide")
st.title("🚗 Hệ Thống Giám Sát Đỗ Xe Thông Minh")

# Đường dẫn file dữ liệu
data_path = "data/parking_states.csv"

if os.path.exists(data_path):
    df = pd.read_csv(data_path)
    st.subheader("📊 Trạng thái các bãi đỗ mới nhất")
    latest = df.sort_values('timestamp').groupby('parking_id').tail(1)
    st.dataframe(latest, use_container_width=True)
    
    st.subheader("📈 Lịch sử trạng thái")
    all_pids = df['parking_id'].unique().tolist()
    selected_pid = st.selectbox("Chọn mã bãi đỗ để xem chi tiết:", all_pids)
    
    sub_df = df[df['parking_id'] == selected_pid]
    fig = px.line(sub_df, x='timestamp', y='state', 
                 title=f"Diễn biến bãi đỗ {selected_pid} (1=Có xe, 0=Trống)")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning(f"⚠️ Không tìm thấy file dữ liệu tại: {data_path}")
    st.info("Bạn cần chạy simulation trước (scripts/extract_parking.py)")