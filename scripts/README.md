# Scripts Mô Phỏng WSN - Cấu Trúc Thư Mục

## 📁 Tổ Chức Thư Mục

```
scripts/
├── simulation/           # Mô phỏng WSN
│   ├── wsn_sim.py       # Mô phỏng chính với TDMA thích ứng
│   └── compare_ga.py    # So sánh các thuật toán GA
│
├── optimization/         # Tối ưu hóa mạng
│   └── optimize_ga.py   # Thuật toán di truyền cho clustering
│
├── visualization/        # Trực quan hóa mạng
│   ├── visualize_topology.py    # Trực quan hóa topology
│   ├── visualize_deployment.py  # Bản đồ triển khai
│   ├── plot_network.py          # Vẽ đồ thị mạng
│   └── setup_gateways.py        # Công cụ thiết lập gateway
│
├── analysis/            # Phân tích dữ liệu & ML
│   ├── train_lstm.py    # Huấn luyện mô hình LSTM
│   ├── infer.py         # Dự đoán đơn lẻ
│   ├── infer_all.py     # Dự đoán hàng loạt
│   └── infer_realtime.py # Dự đoán thời gian thực
│
├── utils/               # Công cụ tiện ích
│   ├── extract_parking.py           # Trích xuất dữ liệu bãi đỗ
│   └── extract_parking_locations.py # Trích xuất vị trí
│
├── debug/               # Công cụ debug & phân tích
│   ├── debug_round3_pdr.py
│   ├── debug_cost_function.py
│   └── ... (các script debug khác)
│
└── wsn/                 # Thư viện WSN (Modular)
    ├── models/          # Mô hình dữ liệu
    ├── energy/          # Tính toán năng lượng
    ├── routing/         # Thuật toán định tuyến
    ├── tdma/            # Lập lịch TDMA
    └── utils/           # Tiện ích
```

## 🚀 Hướng Dẫn Sử Dụng

### Chạy Mô Phỏng
```bash
cd simulation
python wsn_sim.py
```

### Tối Ưu Hóa Mạng
```bash
cd optimization
python optimize_ga.py
```

### Trực Quan Hóa Kết Quả
```bash
cd visualization
python visualize_topology.py
```

## 📊 Thư Mục Results

Chứa kết quả mô phỏng hiện tại:
- `adaptive_tdma_stats.csv` - Thống kê mô phỏng mới nhất
- `adaptive_tdma_results.png` - Trực quan hóa hiệu suất
- `node_status_log.csv` - Theo dõi trạng thái node
- `round_roles.csv` - Phân công vai trò
- Các file PNG trực quan hóa khác

## 🔧 Thay Đổi Gần Đây

- ✅ Tổ chức scripts thành các thư mục con logic
- ✅ Xóa các file duplicate/cũ
- ✅ Dọn dẹp thư mục results
- ✅ Sửa 3 lỗi nghiêm trọng (orphan nodes, brownout, stuck packets)
- ✅ Đạt PDR 99.71%

## 📝 Lưu Ý

- Tất cả scripts sử dụng đường dẫn tương đối đến `../data` và `../results`
- Thư viện WSN đã được modular hóa nhưng chưa tích hợp hoàn toàn
- Các script debug được giữ lại để troubleshooting

## 📂 Cấu Trúc Dữ Liệu

### Thư mục `../data/`:
```
data/
├── network/        - Cấu hình mạng (vị trí node, gateway)
├── simulation/     - Dữ liệu mô phỏng (topology, stats)
├── predictions/    - Dữ liệu LSTM & dự đoán
└── archive/        - File cũ/backup
```

## 🎯 Kết Quả Hiện Tại

- **PDR tổng thể**: 99.71%
- **Nodes sống**: 100/100
- **Rounds với PDR 100%**: 33/34
- **Hiệu suất năng lượng**: 0.43J/round

## 📖 Tài Liệu

Xem `wsn/README.md` để biết chi tiết về cấu trúc thư viện modular.
