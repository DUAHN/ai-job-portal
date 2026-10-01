# Kết quả huấn luyện mô hình phân loại nhóm ngành

File này do script `backend/ml/train.py` tự tạo. Không sửa tay; chạy lại script để cập nhật.

- Ngày chạy: 2026-10-01 14:45 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Python 3.14.4, scikit-learn 1.9.1
- Hạt giống ngẫu nhiên: 42. Hệ số C chọn trong {0.1, 1, 10, 100} bằng kiểm định chéo 5 phần trên tập huấn luyện, theo macro F1.

## 1. Dữ liệu

| Mục | Số lượng |
|---|---:|
| Tổng số dòng trong resume_atlas.csv | 13389 |
| Loại vì nhãn lạ | 0 |
| Loại vì quá ngắn (dưới 30 từ) | 15 |
| Loại vì trùng nội dung | 1093 |
| Loại vì gần trùng (cùng phần đầu) | 299 |
| Loại vì bị gán nhiều nhãn khác nhau | 409 |
| Tập huấn luyện | 9258 |
| Tập kiểm thử ResumeAtlas | 2315 |
| Tập kiểm thử CV tiếng Việt | 48 |

## 2. So sánh các cấu hình

Accuracy, Macro P/R/F1 và Top-2 đo trên tập kiểm thử ResumeAtlas. Top-2 là tỉ lệ CV có nhãn đúng nằm trong hai ngành mô hình cho điểm cao nhất. Vì nhiều nhãn rất gần nhau (Java, .NET, SQL...), các cột nhóm cha đo theo nhóm của nhãn (xem `app/industry_labels.py`): Top-2 nhóm cha là điều kiện thực sự của bộ lọc tin tuyển dụng.

| Cấu hình | C | Macro F1 (CV 5 phần) | Accuracy | Macro P | Macro R | Macro F1 | Top-2 | Nhóm cha đúng | Top-2 nhóm cha đúng | Accuracy CV Việt | Top-2 CV Việt | Top-2 nhóm cha CV Việt | Thời gian huấn luyện |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 100 | 0.815 | 81.9% | 0.823 | 0.815 | 0.814 | 91.1% | 85.3% | 93.0% | 39.6% | 47.9% | 54.2% | 253 giây |
| TF-IDF + SVM tuyến tính | 100 | 0.827 | 83.3% | 0.836 | 0.828 | 0.829 | 91.8% | 86.6% | 93.6% | 35.4% | 43.8% | 54.2% | 229 giây |
| Embedding + Logistic Regression | 10 | 0.700 | 69.8% | 0.692 | 0.704 | 0.694 | 81.9% | 76.4% | 85.8% | 72.9% | 81.2% | 89.6% | 8 giây |
| Embedding + SVM tuyến tính (chọn) | 1 | 0.706 | 70.6% | 0.710 | 0.707 | 0.701 | 81.3% | 76.7% | 85.2% | 75.0% | 83.3% | 91.7% | 128 giây |

## 3. Mô hình đưa vào hệ thống

Chọn **Embedding + SVM tuyến tính** vì có macro F1 kiểm định chéo cao nhất trong hai cấu hình dùng embedding. Hai cấu hình TF-IDF chỉ dùng làm mốc so sánh: từ vựng của chúng học từ CV tiếng Anh nên không phù hợp với CV tiếng Việt mà hệ thống nhận vào (xem hai cột CV Việt ở bảng trên).

File mô hình: `backend/models/industry_classifier.joblib`.

## 4. Chỉ số từng ngành trên tập kiểm thử ResumeAtlas

| Ngành | Tên tiếng Việt | Precision | Recall | F1 | Số CV |
|---|---|---:|---:|---:|---:|
| ACCOUNTANT | Kế toán | 0.727 | 0.862 | 0.789 | 65 |
| ADVOCATE | Luật | 0.556 | 0.636 | 0.593 | 55 |
| AGRICULTURE | Nông nghiệp | 0.914 | 0.744 | 0.821 | 43 |
| APPAREL | May mặc, thời trang | 0.644 | 0.758 | 0.696 | 62 |
| ARCHITECTURE | Kiến trúc | 0.750 | 0.559 | 0.641 | 59 |
| ARTS | Nghệ thuật | 0.591 | 0.531 | 0.559 | 49 |
| AUTOMOBILE | Ô tô | 0.698 | 0.638 | 0.667 | 58 |
| AVIATION | Hàng không | 0.859 | 0.859 | 0.859 | 64 |
| BANKING | Ngân hàng | 0.843 | 0.782 | 0.811 | 55 |
| BLOCKCHAIN | Blockchain | 0.800 | 1.000 | 0.889 | 8 |
| BPO | Dịch vụ thuê ngoài (BPO) | 0.500 | 0.436 | 0.466 | 39 |
| BUILDING-AND-CONSTRUCTION | Xây dựng | 0.646 | 0.785 | 0.708 | 65 |
| BUSINESS-ANALYST | Phân tích nghiệp vụ | 0.682 | 0.738 | 0.709 | 61 |
| CIVIL-ENGINEER | Kỹ sư dân dụng | 0.818 | 0.763 | 0.789 | 59 |
| CONSULTANT | Tư vấn | 0.375 | 0.182 | 0.245 | 66 |
| DATA-SCIENCE | Khoa học dữ liệu | 0.739 | 0.654 | 0.694 | 52 |
| DATABASE | Cơ sở dữ liệu | 0.727 | 0.600 | 0.658 | 40 |
| DESIGNING | Thiết kế | 0.676 | 0.532 | 0.595 | 47 |
| DEVOPS | DevOps | 0.913 | 0.933 | 0.923 | 45 |
| DIGITAL-MEDIA | Truyền thông số | 0.718 | 0.761 | 0.739 | 67 |
| DOTNET-DEVELOPER | Lập trình .NET | 0.824 | 0.792 | 0.808 | 53 |
| EDUCATION | Giáo dục | 0.670 | 0.818 | 0.737 | 77 |
| ELECTRICAL-ENGINEERING | Kỹ thuật điện | 0.817 | 0.841 | 0.829 | 69 |
| ETL-DEVELOPER | Lập trình ETL | 0.795 | 0.778 | 0.787 | 45 |
| FINANCE | Tài chính | 0.612 | 0.469 | 0.531 | 64 |
| FOOD-AND-BEVERAGES | Ẩm thực, đồ uống | 0.600 | 0.750 | 0.667 | 28 |
| HEALTH-AND-FITNESS | Y tế, sức khỏe, thể hình | 0.781 | 0.862 | 0.820 | 58 |
| HUMAN-RESOURCES | Nhân sự | 0.699 | 0.864 | 0.773 | 59 |
| INFORMATION-TECHNOLOGY | Công nghệ thông tin | 0.647 | 0.660 | 0.653 | 50 |
| JAVA-DEVELOPER | Lập trình Java | 0.785 | 0.911 | 0.843 | 56 |
| MANAGEMENT | Quản lý | 0.308 | 0.129 | 0.182 | 62 |
| MECHANICAL-ENGINEER | Kỹ sư cơ khí | 0.857 | 0.909 | 0.882 | 66 |
| NETWORK-SECURITY-ENGINEER | Kỹ sư an ninh mạng | 0.848 | 0.933 | 0.889 | 60 |
| OPERATIONS-MANAGER | Quản lý vận hành | 0.484 | 0.688 | 0.568 | 64 |
| PMO | Quản lý dự án (PMO) | 0.554 | 0.674 | 0.608 | 46 |
| PUBLIC-RELATIONS | Quan hệ công chúng | 0.714 | 0.678 | 0.696 | 59 |
| PYTHON-DEVELOPER | Lập trình Python | 0.920 | 0.719 | 0.807 | 32 |
| REACT-DEVELOPER | Lập trình React | 0.900 | 0.450 | 0.600 | 20 |
| SALES | Bán hàng | 0.474 | 0.529 | 0.500 | 68 |
| SAP-DEVELOPER | Lập trình SAP | 0.803 | 0.875 | 0.838 | 56 |
| SQL-DEVELOPER | Lập trình SQL | 0.741 | 0.833 | 0.784 | 48 |
| TESTING | Kiểm thử phần mềm | 0.754 | 0.790 | 0.772 | 62 |
| WEB-DESIGNING | Thiết kế web | 0.776 | 0.704 | 0.738 | 54 |

## 5. Ma trận nhầm lẫn trên tập kiểm thử ResumeAtlas

Hàng là ngành thật, cột là ngành mô hình dự đoán. Bản đầy đủ tên ngành ở file `docs/industry-classification-confusion.csv`.

| Thật \ Đoán | ACC | ADV | AGR | APP | ARC | ART | AUT | AVI | BNK | BLK | BPO | BLD | BA | CIV | CSL | DS | DB | DSG | DVO | DM | NET | EDU | ELE | ETL | FIN | FNB | HF | HR | IT | JAV | MGT | MEC | SEC | OPS | PMO | PR | PY | RCT | SAL | SAP | SQL | TST | WEB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ACC** | 56 | · | · | · | · | · | · | · | 1 | · | 1 | 2 | · | · | · | · | · | · | · | · | · | · | · | · | 3 | 1 | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · |
| **ADV** | · | 35 | · | 1 | · | · | · | 1 | 1 | · | 5 | · | 1 | 1 | 1 | · | · | · | · | · | · | 2 | · | · | 1 | · | 1 | 1 | 1 | · | 1 | · | · | · | · | 1 | · | · | 1 | · | · | · | · |
| **AGR** | · | · | 32 | 3 | · | 1 | 1 | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · | · | · | 1 | · | · | · | · | 1 | · | · | 1 | · | · | · | · |
| **APP** | · | 1 | · | 47 | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 2 | · | 1 | · | 1 | · | · | · | · | · | 2 | · | · | · | · | · | 1 | · | 1 | · | · | 5 | · | · | · | · |
| **ARC** | 1 | 2 | · | · | 33 | 1 | · | · | · | · | · | · | · | 1 | 2 | 1 | · | 2 | · | · | 1 | 2 | · | · | · | 2 | · | 1 | 2 | · | · | 1 | 1 | · | 3 | 1 | · | · | · | 1 | · | 1 | · |
| **ART** | · | · | · | · | · | 26 | · | 1 | · | · | 1 | · | · | · | · | · | · | · | · | · | · | 11 | · | · | 1 | 3 | 2 | 1 | · | · | 1 | · | · | 1 | · | 1 | · | · | · | · | · | · | · |
| **AUT** | 1 | 3 | · | 2 | · | 1 | 37 | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 2 | 1 | · | · | · | 1 | · | 1 | · | 1 | 1 | 4 | · | · | · | · | 2 | · | · | · | · |
| **AVI** | 1 | · | · | 1 | · | · | · | 55 | · | · | · | 1 | · | 1 | · | · | · | · | · | · | · | 1 | 1 | · | 1 | · | 1 | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| **BNK** | 2 | · | · | · | · | · | 1 | · | 43 | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | 4 | · | · | · | · | · | 1 | · | · | · | · | · | · | · | 2 | · | · | 1 | · |
| **BLK** | · | · | · | · | · | · | · | · | · | 8 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · |
| **BPO** | · | 2 | · | · | 1 | · | 1 | · | 1 | · | 17 | · | 1 | · | 1 | · | · | · | · | · | · | · | · | · | · | · | 1 | 1 | 1 | · | 1 | 1 | · | 4 | 2 | · | · | · | 3 | 1 | · | · | · |
| **BLD** | · | · | 1 | 1 | 1 | · | · | 1 | · | · | · | 51 | · | 2 | · | · | · | · | · | · | · | 1 | 1 | · | · | · | · | · | · | · | · | 4 | · | 1 | 1 | · | · | · | · | · | · | · | · |
| **BA** | · | · | · | · | · | · | 1 | · | · | · | 1 | · | 45 | · | 1 | · | 2 | · | · | 1 | · | · | · | 1 | 1 | · | · | 1 | · | · | · | · | · | 1 | 2 | · | · | · | · | 1 | · | 1 | 2 |
| **CIV** | 1 | 1 | · | · | 1 | 1 | · | 1 | · | · | · | 5 | · | 45 | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | · | 1 | · | · | 1 | · | 1 | · | · | · | · | · | · | · |
| **CSL** | · | 2 | 1 | 1 | · | 1 | 1 | 1 | · | · | · | 1 | 2 | 2 | 12 | 2 | · | · | · | · | 1 | 1 | · | 2 | 2 | 1 | · | 2 | 2 | 1 | 1 | · | 2 | 6 | 5 | 2 | · | · | 4 | 7 | · | 1 | · |
| **DS** | · | 1 | · | · | · | · | · | · | · | · | · | · | 4 | · | · | 34 | · | · | · | · | · | 7 | · | 1 | · | · | 2 | · | 2 | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · |
| **DB** | · | · | · | · | · | · | · | · | · | · | · | · | 2 | · | · | 2 | 24 | · | · | · | 2 | · | · | · | · | · | · | · | 2 | 2 | · | · | 1 | · | · | · | · | · | · | · | 4 | · | 1 |
| **DSG** | · | 1 | · | 5 | 3 | 3 | · | 1 | · | · | · | 1 | · | · | · | 1 | · | 25 | · | 3 | · | · | 1 | · | · | · | · | 1 | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | 1 |
| **DVO** | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 42 | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | 1 | · |
| **DM** | · | 1 | · | · | · | 2 | · | · | · | · | 1 | · | · | · | · | 3 | · | 2 | · | 51 | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | 2 | 3 | · | · | 1 | · | · | · | · |
| **NET** | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · | 42 | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · | · | 1 | · | · | 1 | 2 | 1 | 2 |
| **EDU** | · | 2 | · | 1 | · | 2 | · | · | · | · | · | 1 | · | · | 2 | 1 | · | · | · | · | · | 63 | · | · | · | · | 1 | · | · | · | · | · | · | 1 | · | · | · | · | 1 | · | · | 2 | · |
| **ELE** | · | · | · | · | · | · | · | 1 | · | · | · | 3 | · | · | · | · | · | · | · | · | · | · | 58 | · | · | · | 1 | · | · | · | · | 3 | · | 2 | · | · | · | · | · | · | · | 1 | · |
| **ETL** | · | · | · | · | 1 | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | 35 | · | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · | · | 6 | · | · |
| **FIN** | 12 | 1 | · | · | · | · | 1 | · | 4 | · | · | · | 2 | 1 | 2 | · | · | · | · | · | · | 2 | · | · | 30 | · | · | 3 | · | · | · | · | · | · | 1 | · | · | · | 5 | · | · | · | · |
| **FNB** | · | 2 | · | · | · | · | 1 | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | 21 | · | · | · | · | · | · | · | 2 | · | · | · | · | 1 | · | · | · | · |
| **HF** | · | · | 1 | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | 50 | · | · | · | 1 | · | · | 3 | · | · | · | · | · | · | · | 1 | · |
| **HR** | · | 1 | · | · | · | 1 | 1 | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | 51 | · | · | · | · | · | 1 | · | 1 | · | · | 1 | · | · | · | · |
| **IT** | · | 1 | · | · | 1 | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 1 | · | · | · | 1 | · | · | · | · | · | 33 | 1 | 3 | · | 3 | 1 | 1 | · | · | · | · | 1 | · | 2 | · |
| **JAV** | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | 1 | · | · | 1 | · | 1 | · | · | · | · | · | · | · | · | 51 | · | · | · | · | · | · | · | · | · | · | · | · | 1 |
| **MGT** | 2 | 1 | · | 1 | · | · | · | · | 1 | · | 2 | 3 | 1 | · | 5 | · | · | · | 1 | 3 | · | 1 | · | · | 3 | 3 | 2 | 2 | · | · | 8 | · | · | 7 | 8 | 1 | · | · | 6 | · | · | 1 | · |
| **MEC** | · | · | · | 1 | 1 | · | 1 | · | · | · | · | 1 | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | 1 | · | · | 60 | · | · | · | · | · | · | · | · | · | · | · |
| **SEC** | · | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 2 | · | · | · | · | · | 1 | · | · | · | 56 | · | · | · | · | · | · | · | · | · | · |
| **OPS** | · | · | · | · | 1 | · | 1 | 1 | · | · | · | 1 | · | · | · | · | · | · | · | 2 | · | · | 1 | · | 1 | 2 | 1 | 3 | · | · | 3 | · | · | 44 | · | · | · | · | 3 | · | · | · | · |
| **PMO** | · | · | · | · | · | · | · | · | · | · | 3 | 2 | 1 | · | 1 | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 3 | · | · | 2 | 31 | 1 | · | · | · | · | · | 1 | · |
| **PR** | 1 | 3 | · | · | · | 2 | · | · | · | · | · | · | · | · | 1 | · | · | · | · | 3 | · | · | · | · | 1 | · | · | 3 | · | · | · | · | · | 1 | · | 40 | · | · | 2 | · | · | 1 | 1 |
| **PY** | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | 3 | · | 1 | · | 1 | · | · | 3 | · | · | · | · | · | · | · | · | · | · | · | · | 23 | · | · | · | · | · | · |
| **RCT** | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · | 5 | · | · | · | · | · | 1 | · | 9 | · | · | 2 | · | 2 |
| **SAL** | · | 2 | · | 8 | · | 2 | 5 | · | · | · | 2 | 2 | · | · | 1 | · | · | 1 | · | 2 | · | 1 | · | · | · | 2 | · | · | 1 | · | 1 | · | · | 2 | · | · | · | · | 36 | · | · | · | · |
| **SAP** | · | · | · | 1 | · | · | · | · | · | · | · | · | 1 | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | 1 | · | · | · | · | 1 | 49 | · | · | 1 |
| **SQL** | · | · | · | · | · | · | · | · | · | · | · | · | 1 | · | · | · | 3 | · | · | · | 1 | · | · | 1 | · | · | · | · | 1 | · | · | · | · | 1 | · | · | · | · | · | · | 40 | · | · |
| **TST** | · | 1 | · | · | · | 1 | 1 | · | · | · | · | 1 | 3 | 1 | · | · | 1 | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 2 | 1 | · | · | · | · | · | · | · | 49 | · |
| **WEB** | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 1 | · | 4 | · | 4 | 1 | · | · | · | · | · | · | · | 2 | 2 | · | · | · | · | · | · | · | 1 | · | · | · | · | 38 |

### Các cặp nhầm lẫn nhiều nhất

| Nhãn thật | Mô hình đoán | Số CV |
|---|---|---:|
| FINANCE | ACCOUNTANT | 12 |
| ARTS | EDUCATION | 11 |
| SALES | APPAREL | 8 |
| MANAGEMENT | PMO | 8 |
| MANAGEMENT | OPERATIONS-MANAGER | 7 |
| CONSULTANT | SAP-DEVELOPER | 7 |
| DATA-SCIENCE | EDUCATION | 7 |
| ETL-DEVELOPER | SQL-DEVELOPER | 6 |
| CONSULTANT | OPERATIONS-MANAGER | 6 |
| MANAGEMENT | SALES | 6 |

## 6. Ngưỡng độ tin cậy

Độ tin cậy là xác suất cao nhất mô hình gán cho một ngành. Bảng cho biết nếu chỉ tin kết quả khi độ tin cậy đạt ngưỡng thì dùng được cho bao nhiêu CV và đúng tới đâu. Hệ thống dựa vào bảng này để quyết định khi nào lọc tin tuyển dụng theo ngành.

### Tập kiểm thử ResumeAtlas

| Ngưỡng | Tỉ lệ CV đạt ngưỡng | Số CV | Top-1 trong nhóm | Top-2 trong nhóm |
|---:|---:|---:|---:|---:|
| 0.0 | 100.0% | 2315 | 70.6% | 81.3% |
| 0.2 | 94.9% | 2198 | 73.2% | 83.8% |
| 0.3 | 85.2% | 1972 | 77.8% | 87.0% |
| 0.4 | 75.2% | 1741 | 82.3% | 89.9% |
| 0.5 | 64.8% | 1501 | 87.5% | 92.7% |
| 0.6 | 53.2% | 1232 | 91.2% | 94.6% |
| 0.7 | 38.4% | 889 | 94.2% | 96.0% |
| 0.8 | 19.9% | 460 | 95.7% | 97.2% |

### Tập CV tiếng Việt

| Ngưỡng | Tỉ lệ CV đạt ngưỡng | Số CV | Top-1 trong nhóm | Top-2 trong nhóm |
|---:|---:|---:|---:|---:|
| 0.0 | 100.0% | 48 | 75.0% | 83.3% |
| 0.2 | 100.0% | 48 | 75.0% | 83.3% |
| 0.3 | 93.8% | 45 | 80.0% | 86.7% |
| 0.4 | 87.5% | 42 | 81.0% | 88.1% |
| 0.5 | 79.2% | 38 | 86.8% | 92.1% |
| 0.6 | 66.7% | 32 | 90.6% | 96.9% |
| 0.7 | 52.1% | 25 | 88.0% | 96.0% |
| 0.8 | 37.5% | 18 | 88.9% | 94.4% |

## 7. Kết quả trên CV tiếng Việt

- Số CV: 48
- Accuracy: 75.0%
- Top-2 accuracy: 83.3%
- Nhóm cha đúng: 85.4%
- Top-2 nhóm cha đúng: 91.7%
- Macro F1: 0.784

Tập này nhỏ nên chỉ số dao động mạnh, chỉ dùng để đánh giá khả năng dùng mô hình học từ CV tiếng Anh cho CV tiếng Việt.

### Các cặp nhầm lẫn

| Nhãn thật | Mô hình đoán | Số CV |
|---|---|---:|
| SALES | CONSULTANT | 2 |
| AGRICULTURE | ARTS | 1 |
| APPAREL | TESTING | 1 |
| BUILDING-AND-CONSTRUCTION | CIVIL-ENGINEER | 1 |
| BUILDING-AND-CONSTRUCTION | ARCHITECTURE | 1 |
| CONSULTANT | SAP-DEVELOPER | 1 |
| MECHANICAL-ENGINEER | ELECTRICAL-ENGINEERING | 1 |
| HEALTH-AND-FITNESS | EDUCATION | 1 |
| HEALTH-AND-FITNESS | SALES | 1 |
| INFORMATION-TECHNOLOGY | JAVA-DEVELOPER | 1 |
