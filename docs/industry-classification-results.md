# Kết quả huấn luyện mô hình phân loại nhóm ngành

File này do script `backend/ml/train.py` tự tạo. Không sửa tay; chạy lại script để cập nhật.

- Ngày chạy: 2026-09-24 06:17 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Python 3.14.4, scikit-learn 1.9.1
- Hạt giống ngẫu nhiên: 42. Hệ số C chọn trong {0.1, 1, 10, 100} bằng kiểm định chéo 5 phần trên tập huấn luyện, theo macro F1.

## 1. Dữ liệu

| Mục | Số lượng |
|---|---:|
| Tổng số dòng trong Resume.csv | 2484 |
| Loại vì nhãn lạ | 0 |
| Loại vì quá ngắn (dưới 30 từ) | 1 |
| Loại vì trùng nội dung | 2 |
| Tập huấn luyện | 1984 |
| Tập kiểm thử Kaggle | 497 |
| Tập kiểm thử CV tiếng Việt | 48 |

## 2. So sánh các cấu hình

Accuracy, Macro P/R/F1 và Top-2 đo trên tập kiểm thử Kaggle. Top-2 là tỉ lệ CV có nhãn đúng nằm trong hai ngành mô hình cho điểm cao nhất, đây cũng là cách hệ thống lọc tin tuyển dụng.

| Cấu hình | C | Macro F1 (CV 5 phần) | Accuracy | Macro P | Macro R | Macro F1 | Top-2 | Accuracy CV Việt | Top-2 CV Việt | Thời gian huấn luyện |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 100 | 0.591 | 66.4% | 0.668 | 0.624 | 0.619 | 81.9% | 45.8% | 47.9% | 60 giây |
| TF-IDF + SVM tuyến tính | 100 | 0.624 | 69.4% | 0.681 | 0.653 | 0.649 | 83.3% | 47.9% | 50.0% | 30 giây |
| Embedding + Logistic Regression (chọn) | 10 | 0.553 | 59.8% | 0.580 | 0.598 | 0.580 | 73.8% | 83.3% | 89.6% | 1 giây |
| Embedding + SVM tuyến tính | 1 | 0.544 | 59.8% | 0.549 | 0.556 | 0.536 | 76.5% | 79.2% | 85.4% | 12 giây |

## 3. Mô hình đưa vào hệ thống

Chọn **Embedding + Logistic Regression** vì có macro F1 kiểm định chéo cao nhất trong hai cấu hình dùng embedding. Hai cấu hình TF-IDF chỉ dùng làm mốc so sánh: từ vựng của chúng học từ CV tiếng Anh nên không phù hợp với CV tiếng Việt mà hệ thống nhận vào (xem hai cột CV Việt ở bảng trên).

File mô hình: `backend/models/industry_classifier.joblib`.

## 4. Chỉ số từng ngành trên tập kiểm thử Kaggle

| Ngành | Tên tiếng Việt | Precision | Recall | F1 | Số CV |
|---|---|---:|---:|---:|---:|
| ACCOUNTANT | Kế toán | 0.625 | 0.833 | 0.714 | 24 |
| ADVOCATE | Luật | 0.350 | 0.292 | 0.318 | 24 |
| AGRICULTURE | Nông nghiệp | 0.600 | 0.692 | 0.643 | 13 |
| APPAREL | May mặc, thời trang | 0.500 | 0.421 | 0.457 | 19 |
| ARTS | Nghệ thuật | 0.364 | 0.190 | 0.250 | 21 |
| AUTOMOBILE | Ô tô | 0.231 | 0.429 | 0.300 | 7 |
| AVIATION | Hàng không | 0.833 | 0.652 | 0.732 | 23 |
| BANKING | Ngân hàng | 0.789 | 0.652 | 0.714 | 23 |
| BPO | Dịch vụ thuê ngoài (BPO) | 0.429 | 0.750 | 0.545 | 4 |
| BUSINESS-DEVELOPMENT | Phát triển kinh doanh | 0.500 | 0.667 | 0.571 | 24 |
| CHEF | Đầu bếp, ẩm thực | 0.800 | 0.667 | 0.727 | 24 |
| CONSTRUCTION | Xây dựng | 0.737 | 0.636 | 0.683 | 22 |
| CONSULTANT | Tư vấn | 0.143 | 0.087 | 0.108 | 23 |
| DESIGNER | Thiết kế | 0.842 | 0.762 | 0.800 | 21 |
| DIGITAL-MEDIA | Truyền thông số | 0.625 | 0.526 | 0.571 | 19 |
| ENGINEERING | Kỹ thuật | 0.714 | 0.625 | 0.667 | 24 |
| FINANCE | Tài chính | 0.650 | 0.542 | 0.591 | 24 |
| FITNESS | Thể hình, thể thao | 0.630 | 0.708 | 0.667 | 24 |
| HEALTHCARE | Y tế, chăm sóc sức khỏe | 0.480 | 0.522 | 0.500 | 23 |
| HR | Nhân sự | 0.741 | 0.909 | 0.816 | 22 |
| INFORMATION-TECHNOLOGY | Công nghệ thông tin | 0.633 | 0.792 | 0.704 | 24 |
| PUBLIC-RELATIONS | Quan hệ công chúng | 0.538 | 0.636 | 0.583 | 22 |
| SALES | Bán hàng | 0.652 | 0.652 | 0.652 | 23 |
| TEACHER | Giáo dục | 0.519 | 0.700 | 0.596 | 20 |

## 5. Ma trận nhầm lẫn trên tập kiểm thử Kaggle

Hàng là ngành thật, cột là ngành mô hình dự đoán. Bản đầy đủ tên ngành ở file `docs/industry-classification-confusion.csv`.

| Thật \ Đoán | ACC | ADV | AGR | APP | ART | AUT | AVI | BNK | BPO | BD | CHF | CON | CSL | DES | DM | ENG | FIN | FIT | HC | HR | IT | PR | SAL | TEA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ACC** | 20 | 1 | · | · | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 2 | · |
| **ADV** | · | 7 | 1 | · | 1 | 2 | · | · | · | · | · | · | 2 | · | · | · | · | 2 | 4 | 2 | · | 1 | 2 | · |
| **AGR** | · | 1 | 9 | · | · | 1 | · | · | · | · | · | · | · | · | · | 1 | · | · | 1 | · | · | · | · | · |
| **APP** | · | · | · | 8 | 1 | 1 | · | · | · | 3 | · | · | · | 1 | · | · | · | 1 | · | 1 | · | 1 | 2 | · |
| **ART** | · | · | 1 | 1 | 4 | · | · | · | 1 | · | · | · | · | · | 1 | · | · | 1 | 1 | · | 1 | 2 | 1 | 7 |
| **AUT** | · | 1 | · | · | · | 3 | 1 | · | 1 | · | · | · | · | · | · | 1 | · | · | · | · | · | · | · | · |
| **AVI** | · | · | 1 | 1 | 1 | 1 | 15 | · | · | · | · | · | 1 | · | · | · | 1 | · | · | 1 | 1 | · | · | · |
| **BNK** | · | 3 | · | · | · | · | · | 15 | 1 | · | · | · | · | · | · | · | 2 | · | · | · | 1 | 1 | · | · |
| **BPO** | · | · | · | · | · | · | · | · | 3 | · | · | · | · | · | · | · | · | · | 1 | · | · | · | · | · |
| **BD** | 1 | 1 | · | · | · | 1 | · | 1 | · | 16 | 1 | · | · | · | 1 | · | · | · | 1 | 1 | · | · | · | · |
| **CHF** | · | · | · | · | 1 | 1 | · | · | · | · | 16 | 1 | · | · | · | · | · | · | 2 | · | · | · | · | 3 |
| **CON** | · | · | 1 | 1 | 2 | · | · | 1 | · | · | · | 14 | 1 | 1 | · | 1 | · | · | · | · | · | · | · | · |
| **CSL** | 2 | 2 | 1 | · | · | 1 | · | 1 | · | 5 | · | · | 2 | · | 1 | · | 2 | · | 1 | · | 3 | 2 | · | · |
| **DES** | · | · | · | 2 | · | · | 1 | · | · | · | · | 1 | · | 16 | 1 | · | · | · | · | · | · | · | · | · |
| **DM** | · | · | · | 1 | · | 1 | · | · | · | 1 | · | · | 1 | 1 | 10 | · | · | · | · | · | 1 | 3 | · | · |
| **ENG** | · | · | · | · | · | · | · | · | · | · | · | 2 | 3 | · | · | 15 | · | · | · | · | 3 | · | · | 1 |
| **FIN** | 9 | · | · | · | · | · | · | 1 | · | · | · | · | 1 | · | · | · | 13 | · | · | · | · | · | · | · |
| **FIT** | · | 1 | · | · | · | · | · | · | 1 | 2 | · | · | · | · | · | · | · | 17 | · | · | · | 1 | · | 2 |
| **HC** | · | 1 | 1 | · | · | · | · | · | · | · | 1 | · | 1 | · | 1 | · | 1 | 3 | 12 | 1 | 1 | · | · | · |
| **HR** | · | 1 | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | · | 1 | 20 | · | · | · | · |
| **IT** | · | · | · | · | · | · | 1 | · | · | · | · | · | 1 | · | · | 3 | · | · | · | · | 19 | · | · | · |
| **PR** | · | · | · | · | · | · | · | · | · | 2 | · | · | 1 | · | · | · | 1 | 2 | · | 1 | · | 14 | 1 | · |
| **SAL** | · | 1 | · | 2 | · | · | · | · | · | 2 | 1 | 1 | · | · | · | · | · | · | · | · | · | 1 | 15 | · |
| **TEA** | · | · | · | · | 1 | · | · | · | · | 1 | 1 | · | · | · | 1 | · | · | 1 | 1 | · | · | · | · | 14 |

### Các cặp nhầm lẫn nhiều nhất

| Nhãn thật | Mô hình đoán | Số CV |
|---|---|---:|
| FINANCE | ACCOUNTANT | 9 |
| ARTS | TEACHER | 7 |
| CONSULTANT | BUSINESS-DEVELOPMENT | 5 |
| ADVOCATE | HEALTHCARE | 4 |
| BANKING | ADVOCATE | 3 |
| HEALTHCARE | FITNESS | 3 |
| CHEF | TEACHER | 3 |
| APPAREL | BUSINESS-DEVELOPMENT | 3 |
| DIGITAL-MEDIA | PUBLIC-RELATIONS | 3 |
| ENGINEERING | CONSULTANT | 3 |

## 6. Ngưỡng độ tin cậy

Độ tin cậy là xác suất cao nhất mô hình gán cho một ngành. Bảng cho biết nếu chỉ tin kết quả khi độ tin cậy đạt ngưỡng thì dùng được cho bao nhiêu CV và đúng tới đâu. Hệ thống dựa vào bảng này để quyết định khi nào lọc tin tuyển dụng theo ngành.

### Tập kiểm thử Kaggle

| Ngưỡng | Tỉ lệ CV đạt ngưỡng | Số CV | Top-1 trong nhóm | Top-2 trong nhóm |
|---:|---:|---:|---:|---:|
| 0.0 | 100.0% | 497 | 59.8% | 73.8% |
| 0.2 | 94.4% | 469 | 62.0% | 76.3% |
| 0.3 | 81.9% | 407 | 65.6% | 79.9% |
| 0.4 | 66.6% | 331 | 72.5% | 83.7% |
| 0.5 | 53.7% | 267 | 78.3% | 86.9% |
| 0.6 | 44.5% | 221 | 81.4% | 88.7% |
| 0.7 | 32.8% | 163 | 86.5% | 90.2% |
| 0.8 | 23.7% | 118 | 89.8% | 92.4% |

### Tập CV tiếng Việt

| Ngưỡng | Tỉ lệ CV đạt ngưỡng | Số CV | Top-1 trong nhóm | Top-2 trong nhóm |
|---:|---:|---:|---:|---:|
| 0.0 | 100.0% | 48 | 83.3% | 89.6% |
| 0.2 | 91.7% | 44 | 84.1% | 90.9% |
| 0.3 | 85.4% | 41 | 82.9% | 90.2% |
| 0.4 | 79.2% | 38 | 84.2% | 92.1% |
| 0.5 | 66.7% | 32 | 90.6% | 100.0% |
| 0.6 | 52.1% | 25 | 96.0% | 100.0% |
| 0.7 | 45.8% | 22 | 95.5% | 100.0% |
| 0.8 | 35.4% | 17 | 100.0% | 100.0% |

## 7. Kết quả trên CV tiếng Việt

- Số CV: 48
- Accuracy: 83.3%
- Top-2 accuracy: 89.6%
- Macro F1: 0.828

Tập này nhỏ nên chỉ số dao động mạnh, chỉ dùng để đánh giá khả năng dùng mô hình học từ CV tiếng Anh cho CV tiếng Việt.

### Các cặp nhầm lẫn

| Nhãn thật | Mô hình đoán | Số CV |
|---|---|---:|
| ADVOCATE | BUSINESS-DEVELOPMENT | 1 |
| AGRICULTURE | INFORMATION-TECHNOLOGY | 1 |
| APPAREL | ENGINEERING | 1 |
| ARTS | DESIGNER | 1 |
| AUTOMOBILE | AVIATION | 1 |
| BPO | INFORMATION-TECHNOLOGY | 1 |
| CONSULTANT | BUSINESS-DEVELOPMENT | 1 |
| FINANCE | BANKING | 1 |
