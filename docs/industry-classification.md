# Phân loại nhóm ngành của CV

Đây là mô hình tự huấn luyện đầu tiên của đề tài. Mô hình nhận văn bản CV và
trả về một nhóm ngành kèm độ tin cậy. Kết quả được dùng để lọc trước danh sách
tin tuyển dụng, trước khi chấm điểm ngữ nghĩa.

Phương án đã chốt:

- Vector hóa văn bản bằng `app/embedding.py` đã có, rồi huấn luyện bộ phân loại
  scikit-learn (Logistic Regression hoặc SVM).
- Không fine-tune Sentence Transformers, không huấn luyện LLM.
- Giữ nguyên 43 ngành của bộ dữ liệu gốc ResumeAtlas (`app/industry_labels.py`).
- Vì nhiều ngành là vai trò lập trình hoặc dữ liệu rất gần nhau (Java, .NET, SQL,
  ETL...), 43 ngành được gom thành 18 nhóm cha (`INDUSTRY_GROUPS`). Bộ lọc tin
  tuyển dụng so khớp theo nhóm cha, nên nhầm Java với .NET không làm mất tin.
  Giao diện vẫn hiện ngành chi tiết.

## Dữ liệu

| Nguồn | Vai trò | Nơi lưu |
|---|---|---|
| ResumeAtlas (Hugging Face `ahmedheakl/resume-atlas`, 13.389 dòng, 43 ngành, giấy phép MIT; còn 11.573 CV sau làm sạch) | Huấn luyện (80%) và kiểm thử (20%) | `backend/data/raw/` |
| 30–50 CV tiếng Việt tự thu, tự gán nhãn | Chỉ kiểm thử, không đưa vào huấn luyện | `backend/data/private/` |

Toàn bộ `backend/data/` nằm trong `.gitignore`, chỉ trừ `README.md` và file mẫu
`labels.example.csv`. Cách tải dữ liệu và đặt file xem `backend/data/README.md`.

## Chuẩn bị dữ liệu

```powershell
.venv\Scripts\python.exe -m ml.prepare_data
```

Script `backend/ml/prepare_data.py` làm lần lượt:

1. Đọc cột `Text` và `Category` của `resume_atlas.csv` (tải bằng
   `.venv\Scripts\python.exe -m ml.download_resume_atlas`).
2. Làm sạch văn bản bằng `app/industry_text.py`: chuẩn hóa Unicode, bỏ ký tự
   điều khiển, email, đường link, số điện thoại và khoảng trắng thừa. Hàm này
   được dùng lại khi dự đoán nên văn bản luôn được xử lý giống nhau.
3. Loại dòng có nhãn không thuộc 43 ngành, CV dưới 30 từ, CV trùng nội dung, CV
   gần trùng (cùng 50 từ đầu) và CV cùng nội dung nhưng bị gán nhiều nhãn khác
   nhau (dữ liệu mâu thuẫn, khoảng 400 dòng).
4. Chia 80/20 theo tỉ lệ từng ngành (stratified), hạt giống ngẫu nhiên 42.
5. Đọc CV tiếng Việt trong `data/private/cvs/` theo nhãn trong
   `data/private/labels.csv`. Bản ghi được đánh mã `vi-001`, `vi-002`... để tên
   file không xuất hiện trong kết quả.

| File tạo ra | Nội dung |
|---|---|
| `data/processed/train.csv` | Tập huấn luyện, gồm các cột `id`, `label`, `text` |
| `data/processed/test.csv` | Tập kiểm thử |
| `data/processed/dataset_summary.json` | Số dòng bị loại và số CV từng ngành, dùng cho báo cáo |
| `data/private/vi_test.csv` | Tập kiểm thử CV tiếng Việt |

## Huấn luyện và đánh giá

```powershell
.venv\Scripts\python.exe -m ml.train
```

### Vector hóa

| Đầu vào | Cách làm |
|---|---|
| TF-IDF | Từ đơn và cặp từ, bỏ từ xuất hiện dưới 2 CV hoặc trên 90% CV, tối đa 50.000 đặc trưng, tần suất lấy log |
| Embedding | `app/industry_features.py`: chia CV thành các đoạn 80 từ, lấy tối đa 8 đoạn đầu, sinh vector từng đoạn bằng `app/embedding.py`, lấy trung bình rồi chuẩn hóa độ dài 1 |

Phải chia đoạn vì mô hình `paraphrase-multilingual-MiniLM-L12-v2` chỉ đọc
khoảng 128 token đầu của mỗi văn bản. Nếu đưa nguyên CV vào, mô hình chỉ thấy
vài dòng đầu.

Vector sinh ra được lưu tạm ở `data/processed/embeddings-*.npz` và
`data/private/embeddings-vi.npz`. Lần chạy sau dùng lại nếu dữ liệu và mô hình
không đổi.

### Bốn cấu hình so sánh

| Cấu hình | Bộ phân loại | Được đưa vào hệ thống |
|---|---|---|
| `tfidf-logreg` | Logistic Regression | Không, chỉ làm mốc |
| `tfidf-svm` | LinearSVC, hiệu chỉnh xác suất bằng `CalibratedClassifierCV` | Không, chỉ làm mốc |
| `embedding-logreg` | Logistic Regression | Có thể |
| `embedding-svm` | LinearSVC, hiệu chỉnh xác suất | Có thể |

- Mọi bộ phân loại dùng `class_weight="balanced"` vì BPO và AUTOMOBILE có ít
  CV hơn hẳn các ngành khác.
- Hệ số C được chọn trong {0.1, 1, 10, 100} bằng kiểm định chéo 5 phần trên tập
  huấn luyện, theo macro F1. Tập kiểm thử không tham gia vào việc chọn.
- Mô hình đưa vào hệ thống là cấu hình embedding có macro F1 kiểm định chéo cao
  hơn. Không chọn cấu hình TF-IDF vì từ vựng của nó chỉ gồm từ tiếng Anh.

### Chỉ số đánh giá

- Accuracy, precision, recall, F1 trung bình macro (các ngành có trọng số như
  nhau) và weighted.
- Top-2 accuracy: nhãn đúng nằm trong hai ngành có xác suất cao nhất. Đây là
  chỉ số sát với cách hệ thống lọc tin tuyển dụng.
- Ma trận nhầm lẫn 24 × 24 và các cặp ngành hay bị nhầm.
- Đánh giá riêng trên tập CV tiếng Việt.

### File tạo ra

| File | Commit | Nội dung |
|---|---|---|
| `backend/models/industry_classifier.joblib` | Có | Mô hình được chọn kèm thông tin cần để dự đoán |
| `backend/models/industry_classifier.json` | Có | Thông tin mô hình dạng đọc được |
| `docs/industry-classification-results.md` | Có | Bảng dữ liệu, bảng so sánh, chỉ số từng ngành, ma trận nhầm lẫn |
| `docs/industry-classification-confusion.csv` | Có | Ma trận nhầm lẫn để vẽ biểu đồ trong Excel hoặc Word |

Các file trên chỉ chứa số liệu tổng hợp và tham số mô hình, không chứa nội dung
CV. Mô hình được học từ bộ dữ liệu công khai, không dùng CV tiếng Việt.

## Dự đoán trong hệ thống

| File | Vai trò |
|---|---|
| `app/industry_classifier.py` | Nạp file mô hình một lần, dự đoán ngành, độ tin cậy và năm ngành cao nhất (hiển thị ba) |
| `app/classification_service.py` | Chạy dự đoán cho một CV và lưu vào bảng `cv_classifications` |
| `app/routers/cvs.py` | Gọi phân loại khi tải CV lên; API `GET` và `POST /candidate/cv/classification` |

Mô hình chỉ được dùng khi khớp với cấu hình lúc huấn luyện: cùng phiên bản định
dạng file, cùng mô hình embedding, cùng cách chia đoạn. Nếu không khớp, hoặc
thiếu file, hoặc mô hình Sentence Transformers không chạy, module trả về `None`
và CV đơn giản là chưa có nhóm ngành. Các chức năng khác vẫn chạy bình thường.

CV dưới 20 từ sau khi làm sạch không được phân loại.

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `INDUSTRY_MODEL_PATH` | `backend/models/industry_classifier.joblib` | Đường dẫn file mô hình |
| `INDUSTRY_CLASSIFIER_ENABLED` | `1` | Đặt `0` để tắt phân loại |
| `JOB_MODEL_PATH` | `backend/models/job_classifier.joblib` | Đường dẫn mô hình nhóm nghề của tin |
| `JOB_CLASSIFIER_ENABLED` | `1` | Đặt `0` để quay về dùng mô hình CV cho tin |

## Lọc tin tuyển dụng trước khi chấm điểm

`app/industry_filter.py` dùng nhóm ngành để bỏ bớt tin khác ngành trước khi chạy
phần so khớp ngữ nghĩa trong `app/match_service.py`.

1. CV phải có nhóm ngành. Độ tin cậy từ **0.5** trở lên là CV "rõ ngành", dưới
   mức đó là CV "chưa xác định rõ ngành": giao diện hiện "Chưa xác định rõ
   ngành" (các ngành gần nhất chỉ để tham khảo) và lời giải thích của LLM không
   nêu ngành của CV. Ba nơi này dùng chung hàm `classification_service.is_confident`;
   API phân loại trả thêm `is_confident` và `min_confidence`.
2. CV rõ ngành: lấy **2 ngành cao nhất**. CV chưa rõ ngành vẫn được lọc, theo
   **xác suất cộng dồn**: lấy các ngành cao nhất cho tới khi tổng xác suất đạt
   **0.8**, tối đa **5 ngành**. Nếu 5 ngành đầu vẫn chưa đạt 0.8 thì CV quá mơ hồ,
   không lọc (`reason` là `low_confidence`). Bản ghi phân loại cũ chỉ lưu 3 ngành
   nên có thể không đạt, khi đó cũng không lọc cho tới khi CV được phân loại lại.
   Với từng tin, lấy **2 nhóm nghề cao nhất**
   do mô hình nhóm nghề đoán rồi đổi sang các ngành CV tương ứng
   (`app/job_domains.py`). Tin được giữ nếu có ít nhất một ngành chung với CV.
   Nếu một trong hai nhóm nghề không có ngành CV tương ứng (Logistics, Ngôn ngữ,
   Nghề khác) thì tin luôn được giữ.
3. Tin quá ít chữ, không phân loại được, luôn được giữ.
4. Lọc xong còn dưới **3 tin** thì bỏ lọc, chấm toàn bộ tin đang tuyển.

Mô hình phân loại tin đọc thẳng **vector đã lưu** của tin trong `job_embeddings`
(cùng vector dùng để chấm điểm ngữ nghĩa), không sinh lại từ văn bản, nên mỗi tin
chỉ bị sinh vector một lần. Tin quá ít chữ (dưới 20 từ) vẫn bị bỏ qua như trước.

Nhóm nghề của tin được dự đoán bằng mô hình riêng cho tin tuyển dụng
(`app/job_classifier.py`, xem mục cuối), lưu vào bảng `job_classifications`.
Cột `model_name` bắt đầu bằng `job-` cho biết nhãn đã lưu là mã nhóm nghề. Tin
chỉ được phân loại lại khi nhà tuyển dụng sửa nội dung, hoặc khi mô hình đổi
(`model_name` khác).

Chưa có file `backend/models/job_classifier.joblib`, file không dùng được, hoặc
đặt `JOB_CLASSIFIER_ENABLED=0` thì hệ thống quay về cách cũ: dùng mô hình ngành
của CV để đoán 2 ngành cao nhất của tin rồi so trực tiếp với CV.

API `GET` và `POST /candidate/job-recommendations` trả thêm trường
`industry_filter` cho biết có lọc hay không, lý do, các ngành dùng để lọc, số tin
được xét và số tin còn lại. Trang "CV của tôi" hiện một dòng giải thích phía
trên danh sách gợi ý.

### Vì sao chọn ngưỡng 0.5 và top-2

Theo bảng "Ngưỡng độ tin cậy" trong `docs/industry-classification-results.md`
của lần huấn luyện hiện tại:

| Ngưỡng | Tập ResumeAtlas: tỉ lệ CV được lọc | Top-2 đúng | CV tiếng Việt: tỉ lệ CV được lọc | Top-2 đúng |
|---:|---:|---:|---:|---:|
| 0.0 (luôn lọc) | 100% | 81,3% | 100% | 83,3% |
| 0.4 | 75,2% | 89,9% | 87,5% | 88,1% |
| **0.5** | **64,8%** | **92,7%** | **79,2%** | **92,1%** |
| 0.6 | 53,2% | 94,6% | 66,7% | 96,9% |

- Nếu luôn lọc, gần 1/5 CV tiếng Anh sẽ bị bỏ mất các tin đúng ngành (đo theo
  ngành chi tiết, chưa tính việc gom nhóm cha).
- Ở ngưỡng 0.5, trong nhóm CV được lọc có gần 93% (tiếng Anh) và 92% (tiếng
  Việt) CV có ngành đúng nằm trong 2 ngành đầu. Gần 2/3 số CV vẫn được lọc.
- Lên 0.6 thì độ đúng tăng thêm khoảng 2 điểm nhưng số CV được lọc giảm rõ.
- Dùng top-2 thay vì chỉ 1 ngành vì top-1 ở ngưỡng 0.5 chỉ đúng 87,5% trên tập
  ResumeAtlas.
- Khi so theo nhóm cha, tỉ lệ đúng cao hơn: Top-2 nhóm cha đạt 85,2% trên toàn
  tập kiểm thử (không áp ngưỡng) và 91,7% trên CV tiếng Việt (48 CV), xem
  `docs/industry-classification-results.md`.

Các giá trị trên đổi được bằng biến môi trường, không cần sửa code:

| Biến môi trường | Mặc định |
|---|---|
| `INDUSTRY_FILTER_MIN_CONFIDENCE` | `0.5` |
| `INDUSTRY_FILTER_TOP_LABELS` | `2` |
| `INDUSTRY_FILTER_MIN_JOBS` | `3` |
| `INDUSTRY_FILTER_CUMULATIVE_PROB` | `0.8` |
| `INDUSTRY_FILTER_MAX_LABELS` | `5` |

Hai giá trị cuối (xác suất cộng dồn 0.8, tối đa 5 ngành) đã được đo bằng
`python -m ml.evaluate_cumulative_filter` (chi tiết ở `docs/cumulative-filter-results.md`).
Script thử xác suất 0.6 đến 0.9 và tối đa 3 đến 8 ngành trên tập kiểm thử, chỉ tính các
CV có độ tin cậy dưới 0.5 (814 trên 2315 CV tiếng Anh). "Giữ đúng ngành" là xác suất
ngành đúng của CV nằm trong tập ngành giữ lại, tức tin đúng ngành không bị loại oan:

| Cách lọc CV chưa rõ ngành | CV được lọc | Giữ đúng ngành (chung) | Phần nhãn giữ lại |
|---|---:|---:|---:|
| Không lọc | 0% | 100% | 100% |
| Luôn lọc bằng 2 ngành đầu | 100% | 68,6% | 14,6% |
| Cộng dồn 0.7, tối đa 5 ngành | 62,2% | 92,3% | 52,0% |
| **Cộng dồn 0.8, tối đa 5 ngành (đang dùng)** | **31,6%** | **96,1%** | **75,9%** |
| Cộng dồn 0.8, tối đa 6 ngành | 41,6% | 95,3% | 69,4% |
| Cộng dồn 0.9, tối đa 5 ngành | 6,3% | 99,5% | 95,2% |

- Luôn lọc bằng 2 ngành đầu làm khoảng 1/3 CV chưa rõ ngành mất hết tin đúng ngành, nên
  các CV này không được lọc theo cách đó.
- Cặp 0.8 và 5 ngành giữ đúng ngành 96,1%, đạt mức mục tiêu 95%. Script đề xuất 0.8 và 6
  ngành vì lọc mạnh hơn một chút, nhưng chỉ bỏ thêm 6,5 điểm % nhãn đổi lấy 0,8 điểm %
  giữ đúng ngành, lại phải tăng số ngành lưu và phân loại lại mọi CV, nên giữ 0.8 và 5.
- Tập CV tiếng Việt chỉ có 10 CV chưa rõ ngành (0.8 và 5 ngành giữ đúng 90%), quá ít để
  kết luận.
- Đo trên ngành của CV, chưa đo trên tin tuyển dụng thật; mô hình lưu 5 ngành cao nhất
  của mỗi CV (giao diện chỉ hiện 3). Chọn tối đa trên 5 ngành thì phải tăng
  `TOP_LABEL_COUNT` trong `app/industry_classifier.py` và phân loại lại CV.

### Giới hạn

- Tập CV tiếng Việt hiện là CV tổng hợp do AI tạo (xem `data/private/NGUON.md`
  trên máy), không phải CV thật. Kết quả trên tập này chỉ mang tính tham khảo.
- BPO chỉ có 4 CV và AUTOMOBILE 7 CV trong tập kiểm thử, nên chỉ số của hai
  ngành này dao động mạnh.
- Mô hình học từ CV nhưng cũng được dùng để phân loại tin tuyển dụng. Độ chính
  xác trên tin tuyển dụng được đo riêng bằng bộ VietJobs (mục "Đánh giá trên tin
  tuyển dụng" bên dưới). Quy tắc so top-2 với top-2 giúp giảm việc loại oan.

## Đánh giá trên tin tuyển dụng

Script `backend/ml/evaluate_job_classification.py` đo độ chính xác của mô hình khi
đoán ngành cho tin tuyển dụng, đúng như cách bộ lọc đang dùng.

Dữ liệu là bộ **VietJobs**: 48.092 tin tuyển dụng tiếng Việt thu thập từ TopCV
năm 2025, mỗi tin gán một trong 16 nhóm nghề. Cách tải xem `backend/data/README.md`.
Bài báo giới thiệu: *VietJobs: A Vietnamese Job Advertisement Dataset*
(arXiv 2603.05262, LREC 2026).

16 nhóm nghề rộng hơn 43 ngành của mô hình, nên mỗi nhóm được ánh xạ sang một
tập nhóm cha chấp nhận được (`app/job_domains.py`), rồi mở thành mọi ngành thuộc
các nhóm cha đó. Ví dụ nhóm "Công nghệ thông tin, kỹ thuật số" chấp nhận hai
nhóm cha "Công nghệ thông tin" và "Dữ liệu", tức mọi ngành lập trình, DevOps,
Kiểm thử, Khoa học dữ liệu, SQL, ETL... Ba nhóm không có ngành tương ứng (Logistics, Ngôn ngữ và biên dịch,
Nghề khác) bị loại khỏi đánh giá.

| Chỉ số | Cách tính |
|---|---|
| Top-1 đúng | Ngành có xác suất cao nhất nằm trong tập chấp nhận |
| Top-2 đúng | Một trong hai ngành cao nhất nằm trong tập chấp nhận; sát với cách bộ lọc so top-2 |
| Tỉ lệ tin đạt ngưỡng | Tỉ lệ tin có độ tin cậy từ `INDUSTRY_FILTER_MIN_CONFIDENCE` |

Văn bản của tin được ghép từ `job_title`, `description`, `requirements_text` bằng
đúng hàm `build_job_text` mà hệ thống dùng. Mặc định lấy ngẫu nhiên tối đa 100
tin mỗi nhóm (hạt giống 42) để chạy nhanh.

Cách chạy, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m ml.evaluate_job_classification
```

Tùy chọn: `--per-domain N` đổi số tin mỗi nhóm (`0` là lấy toàn bộ, chạy lâu),
`--file` chỉ đường dẫn file CSV khác.

Kết quả ghi vào `docs/job-classification-results.md` và
`backend/data/job_eval/results.json` (không commit). Nếu script báo không nhận
ra giá trị `category` nào, sửa từ khóa trong `VIETJOBS_DOMAINS`
(`app/job_domains.py`) rồi chạy lại.

## Mô hình nhóm nghề riêng cho tin tuyển dụng

Kết quả ở mục trên cho thấy mô hình học từ CV tiếng Anh đoán nhóm nghề của tin
tuyển dụng tiếng Việt chưa tốt: top-2 chỉ đúng khoảng 55%, nhóm Du lịch chỉ 19%,
nhóm Công nghệ thông tin 41%. Script `backend/ml/train_job_classifier.py` huấn
luyện một mô hình riêng cho tin tuyển dụng, học thẳng 16 nhóm nghề của VietJobs.
Kết quả so sánh (`docs/job-classifier-results.md`) cho thấy bộ lọc mới giữ đúng
84,5% tin cùng lĩnh vực thay vì 57,1%, đổi lại tỉ lệ loại đúng tin khác lĩnh vực
giảm từ 88,8% xuống 81,0%. Vì loại oan tin phù hợp gây hại cho ứng viên hơn việc
còn sót vài tin khác ngành (các tin này vẫn bị điểm phù hợp đẩy xuống dưới), hệ
thống dùng mô hình mới để lọc.

Các bước:

1. Đọc VietJobs, gán nhóm nghề bằng `app/job_domains.py`, ghép văn bản bằng
   `build_job_text` và làm sạch bằng `clean_classifier_text` như lúc dự đoán.
   Bỏ tin dưới 20 từ và tin trùng nội dung.
2. Lấy ngẫu nhiên tối đa 1.500 tin mỗi nhóm (hạt giống 42), chia 80/20 theo tỉ
   lệ từng nhóm.
3. So bốn cấu hình như mô hình CV. Chỉ cấu hình embedding được đưa vào hệ thống
   vì đọc được cả tin tiếng Anh; TF-IDF chỉ làm mốc.
4. So bộ lọc cũ và mới trên cùng tập kiểm thử:

| Cách lọc | Tập ngành của một tin |
|---|---|
| Cũ | Hai ngành CV cao nhất do mô hình ngành của CV đoán cho tin |
| Mới | Các ngành CV thuộc hai nhóm nghề cao nhất do mô hình mới đoán; nếu một trong hai nhóm không có ngành CV tương ứng thì tin luôn được giữ |

| Chỉ số | Ý nghĩa |
|---|---|
| Giữ đúng | Tỉ lệ tin còn lại khi ứng viên thuộc cùng lĩnh vực với tin; càng cao càng ít loại oan |
| Loại đúng | Tỉ lệ tin bị loại khi ứng viên thuộc lĩnh vực không liên quan; càng cao bộ lọc càng có ích |

Cách chạy, tại thư mục `backend`:

```powershell
.venv\Scripts\python.exe -m ml.train_job_classifier
```

Tùy chọn `--per-domain N` đổi số tin tối đa mỗi nhóm (`0` là toàn bộ, rất lâu).
Lần chạy đầu phải sinh vector cho gần 20.000 tin nên có thể mất vài chục phút;
vector được lưu trong `backend/data/job_eval/` để các lần sau dùng lại.

| File tạo ra | Commit | Nội dung |
|---|---|---|
| `backend/models/job_classifier.joblib` | Có | Mô hình nhóm nghề kèm thông tin cần để dự đoán |
| `backend/models/job_classifier.json` | Có | Thông tin mô hình dạng đọc được |
| `docs/job-classifier-results.md` | Có | Dữ liệu, so sánh cấu hình, chỉ số từng nhóm, so sánh bộ lọc cũ và mới |
