# So khớp ngữ nghĩa và đề xuất việc làm

Tài liệu mô tả cách hệ thống chấm mức độ phù hợp giữa CV của ứng viên và tin
tuyển dụng, cách xếp hạng việc làm gợi ý, giới hạn của cách làm hiện tại và
hướng nâng cấp.

## 1. Vị trí trong quy trình

```
cvs.extracted_text      ─┐
                         ├─ embedding.py ─→ semantic_score
jobs.title + description ┘   (vector và cosine)
+ requirements

cv_extractions.skills   ─┐
                         ├─ job_skills.py ─→ skill_score
jobs.requirements       ─┘   matching.py      matched_skills
+ description                                 missing_skills

                                 ↓
                         overall_score
                                 ↓
                     job_matches (một bản ghi cho mỗi cặp CV và tin)
```

Việc chấm điểm chạy ngay trong request, không chạy nền. Có ba thời điểm:

1. Khi ứng viên tải CV lên: chấm với các tin đang tuyển sau khi lọc theo nhóm
   ngành của CV (xem `docs/industry-classification.md`), theo hai bước ở mục
   "Chấm hai bước" bên dưới.
2. Khi ứng viên mở một tin chưa từng chấm: chấm riêng cặp đó rồi lưu lại.
3. Khi ứng viên bấm chấm lại hoặc làm mới gợi ý.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `backend/app/embedding.py` | Sinh vector cho văn bản và đo độ tương đồng |
| `backend/app/job_skills.py` | Đọc yêu cầu kỹ năng từ tin tuyển dụng |
| `backend/app/job_embeddings.py` | Lưu và đọc vector của tin (bảng `job_embeddings`), tính cosine với CV |
| `backend/build_job_embeddings.py` | Script sinh sẵn vector và đọc sẵn kỹ năng cho mọi tin đang tuyển |
| `backend/app/job_skill_cache.py` | Lưu và đọc kỹ năng của tin (bảng `job_skill_sets`) |
| `backend/app/score_weights.py` | Đọc trọng số điểm tổng đã học (`models/score_weights.json`), mặc định 60/40 |
| `backend/ml/learn_score_weights.py` | Học trọng số điểm ngữ nghĩa và điểm kỹ năng từ dữ liệu |
| `backend/app/matching.py` | Tính ba điểm số, không đụng tới database |
| `backend/app/match_service.py` | Nối phần tính toán với database, ghi bảng `job_matches` |
| `backend/app/routers/job_matches.py` | Bốn API xem điểm và xem gợi ý |
| `backend/tests/test_embedding.py` | Kiểm thử phần sinh vector |
| `backend/tests/test_job_skills.py` | Kiểm thử phần đọc kỹ năng của tin |
| `backend/tests/test_matching.py` | Kiểm thử phần tính điểm |
| `backend/tests/test_job_embeddings.py` | Kiểm thử phần lưu sẵn vector của tin |
| `backend/tests/test_match_top_k.py` | Kiểm thử chấm hai bước |
| `backend/tests/test_job_skill_cache.py` | Kiểm thử phần lưu sẵn kỹ năng của tin |
| `backend/tests/test_score_weights.py` | Kiểm thử đọc trọng số điểm tổng và script học trọng số |
| `backend/ml/compare_semantic_scoring.py` | So sánh điểm ngữ nghĩa cách cũ và cách chia đoạn |
| `backend/tests/test_semantic_comparison.py` | Kiểm thử script so sánh |
| `backend/tests/test_job_match_api.py` | Kiểm thử API điểm phù hợp của một tin |
| `backend/tests/test_job_recommendation_api.py` | Kiểm thử API đề xuất việc làm |
| `frontend/src/components/JobMatchCard.tsx` | Khối điểm phù hợp ở trang chi tiết việc làm |
| `frontend/src/components/JobRecommendationCard.tsx` | Khối việc làm gợi ý ở trang CV của tôi |
| `frontend/src/lib/matchScore.ts` | Chia điểm thành bốn mức và chọn màu hiển thị |

## 3. Điểm ngữ nghĩa

Mô hình mặc định là `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`,
một mô hình đa ngôn ngữ nên đọc được cả CV tiếng Việt lẫn tiếng Anh. Mô hình
được tải về máy trong lần chạy đầu tiên, các lần sau chạy hoàn toàn offline, và
chỉ được nạp vào bộ nhớ một lần cho cả vòng đời của tiến trình backend.

Toàn văn CV và văn bản tin tuyển dụng (tiêu đề, mô tả, yêu cầu ghép lại) được
biến thành hai vector, `semantic_score` là cosine giữa hai vector đó, quy về
thang 0 đến 100.

**Chia đoạn.** Mô hình chỉ đọc khoảng 128 token đầu của mỗi văn bản, chưa tới
100 từ. Vì vậy cả CV lẫn tin được chia thành các đoạn 80 từ (tối đa 8 đoạn),
mỗi đoạn sinh một vector, rồi lấy trung bình và chuẩn hóa về độ dài 1. Cách chia
này dùng chung với bộ phân loại nhóm ngành (`app/industry_features.py`).

**Lưu sẵn vector của tin.** Vector của mỗi tin được sinh một lần, lần đầu tin
được đem ra chấm, rồi lưu vào bảng `job_embeddings` (`app/job_embeddings.py`).
Các lần chấm sau chỉ cần sinh vector cho CV rồi nhân với các vector đã lưu, nên
thời gian chấm gần như không tăng theo số tin. Mỗi vector lưu kèm tên mô hình và
cách chia đoạn (ví dụ `...MiniLM-L12-v2#chunks-80x8`); đổi mô hình thì vector cũ
tự được tính lại. Nhà tuyển dụng sửa tin thì vector bị xóa và được sinh lại ở
lần chấm kế tiếp.

Vector này cũng được dùng để phân loại nhóm nghề của tin (`app/industry_filter.py`):
mô hình phân loại đọc thẳng vector đã lưu thay vì sinh lại từ văn bản, nên mỗi tin chỉ
bị sinh vector một lần cho cả việc lọc theo ngành lẫn chấm điểm.

| Cột của `job_embeddings` | Nội dung |
|---|---|
| `job_id` | Tin tuyển dụng, mỗi tin một bản ghi |
| `vector` | 384 số thực 32 bit ghi liền nhau (khoảng 1,5 KB mỗi tin) |
| `model_name` | Tên mô hình kèm cách chia đoạn |
| `created_at` | Thời điểm sinh vector |

**Chấm hai bước.** Khi tải CV lên hoặc làm mới gợi ý:

1. So vector của CV với vector đã lưu của **mọi** tin đang tuyển qua bộ lọc
   nhóm ngành. Bước này chỉ là một phép nhân ma trận nên vẫn nhanh khi có hàng
   nghìn tin.
2. Lấy `MATCH_TOP_K` tin giống nhất (mặc định 200), tính điểm kỹ năng, điểm tổng
   và lưu vào `job_matches`. Tin bằng điểm thì tin mới hơn đứng trước.

Điểm của một tin không phụ thuộc vào các tin khác, nên tin được chọn có điểm
giống hệt khi chấm toàn bộ; bước 1 chỉ quyết định tin nào được lưu. Với CV có độ
tin cậy thấp (bộ lọc nhóm ngành không bật), hệ thống vẫn xét toàn bộ tin nhưng
chỉ lưu K tin gần nhất thay vì lưu kết quả cho mọi tin.

Ở chế độ dự phòng (không có mô hình embedding) không có vector để so, hệ thống
làm như trước: chấm tối đa 100 tin mới nhất qua bộ lọc
(`MAX_JOBS_WITHOUT_EMBEDDING` trong `match_service.py`).

**Đo tác động của cách chia đoạn.** Chia đoạn làm điểm ngữ nghĩa thay đổi, thường
là tăng đều. Script `ml/compare_semantic_scoring.py` chấm cùng một bộ CV (tập kiểm
thử ResumeAtlas, thêm CV tiếng Việt nếu có) với các tin VietJobs bằng cả hai cách, rồi
đo khoảng cách điểm giữa tin cùng ngành và khác ngành, AUC, P@10 và MRR, trên cả
điểm ngữ nghĩa lẫn điểm tổng (có tính kỹ năng). Script cũng tính **ngưỡng tương
đương**: ngưỡng mới giữ nguyên tỉ lệ cặp đạt mỗi mức 75/50/30 như trước khi đổi
cách tính. Kết quả ở `docs/semantic-scoring-comparison.md`.

```powershell
.venv\Scripts\python.exe -m ml.compare_semantic_scoring
```

Sau khi nạp nhiều tin một lúc (ví dụ bằng `seed_jobs.py`), có thể sinh sẵn vector và
đọc sẵn kỹ năng cho mọi tin đang tuyển để ứng viên đầu tiên không phải chờ:

```powershell
.venv\Scripts\python.exe build_job_embeddings.py
```

Hai biến môi trường điều khiển phần này:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MATCH_EMBEDDING_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Tên mô hình dùng để sinh vector |
| `MATCH_USE_EMBEDDING_MODEL` | `1` | Đặt `0` để bỏ qua mô hình và dùng cách dự phòng |
| `MATCH_TOP_K` | `200` | Số tin giống CV nhất được chấm đầy đủ và lưu ở bước 2 |

**Cách dự phòng.** Nếu không nạp được mô hình vì bất kỳ lý do gì — chưa cài được
thư viện, chưa tải được mô hình, máy thiếu bộ nhớ — hệ thống tự chuyển sang
`tfidf-cosine-v1`, một cách tính TF-IDF viết thuần Python, chỉ so trùng từ chứ
không hiểu ngữ nghĩa. Điểm sẽ kém chính xác hơn nhưng hệ thống không dừng. Toàn
bộ kiểm thử chạy ở chế độ này nên không cần tải mô hình và không cần mạng.

Cột `model_name` của mỗi bản ghi `job_matches` luôn ghi tên cách tính đã thực sự
được dùng, nên nhìn vào dữ liệu là biết điểm đó do mô hình (có hậu tố
`#chunks-80x8`) hay do cách dự phòng sinh ra. Ở chế độ dự phòng, bảng
`job_embeddings` không được dùng và điểm được tính trực tiếp như trước.

## 4. Điểm kỹ năng

Kỹ năng của tin tuyển dụng được đọc từ `requirements` và `description` bằng
chính từ điển của phần trích xuất CV (`skill_dictionary.py`), nên tên kỹ năng ở
hai bên luôn cùng một bộ tên chuẩn.

**Lưu sẵn kỹ năng của tin.** Đọc kỹ năng phải quét văn bản với từng cách viết trong từ
điển nên khá tốn thời gian. Kỹ năng của mỗi tin được đọc một lần, lần đầu tin được đem ra
chấm, rồi lưu vào bảng `job_skill_sets` (`app/job_skill_cache.py`). Bản lưu kèm mã băm của
từ điển kỹ năng: sửa từ điển thì bản cũ tự được đọc lại. Nhà tuyển dụng sửa tin thì bản lưu
bị xóa cùng vector và nhóm ngành. Bảng mới được tạo tự động khi khởi động, không cần xóa
database.

Chỉ những kỹ năng **có trong từ điển** mới được nhận. Tin tuyển dụng là văn xuôi
tự do, nếu nhận cả các cụm lạ thì câu như "chăm chỉ, trung thực, chịu được áp
lực" sẽ bị coi là kỹ năng và hiện lên thành kỹ năng ứng viên còn thiếu.

Phần yêu cầu nhận cả tên viết tắt ngắn như `JS`, `SQL`, `R`; phần mô tả chỉ nhận
các tên đủ dài, để tránh nhầm chữ thường thành tên công nghệ.

```
skill_score = số kỹ năng khớp / số kỹ năng tin yêu cầu × 100
```

So sánh bỏ dấu và không phân biệt hoa thường, nên `python`, `Python` và `PYTHON`
là một. Kỹ năng tin yêu cầu mà CV có thì vào `matched_skills`, còn lại vào
`missing_skills`, mỗi danh sách tối đa 30 mục.

## 5. Điểm tổng hợp

```
overall_score = semantic_score × 0.6 + skill_score × 0.4
```

Tỉ lệ mặc định 60/40 là `DEFAULT_SEMANTIC_WEIGHT` và `DEFAULT_SKILL_WEIGHT` trong
`app/score_weights.py`. Script `ml/learn_score_weights.py` học tỉ lệ từ dữ liệu: thử trọng
ngữ nghĩa từ 10% đến 90%, chọn tỉ lệ xếp tin cùng ngành với CV lên trên tin khác ngành tốt
nhất (AUC) trên nửa số CV, rồi kiểm tra lại trên nửa còn lại. Tỉ lệ học được chỉ được dùng
khi hơn tỉ lệ mặc định ít nhất 0,002 AUC ở nửa kiểm tra, không thì giữ 60/40.

**Tỉ lệ đang áp dụng: 80% ngữ nghĩa / 20% kỹ năng**, học bằng
`python -m ml.learn_score_weights --max-semantic-weight 0.8`. AUC nửa kiểm tra là 0,682 so
với 0,631 của 60/40. Khi không giới hạn, AUC tăng dần tới biên 90% (0,705) vì nhãn "cùng
ngành" là nhãn thô, không đo được giá trị của kỹ năng khi xếp hạng trong cùng một ngành. Giới
hạn 80% là lựa chọn để điểm kỹ năng còn ảnh hưởng thật, không phải kết quả tự tìm ra từ dữ
liệu. Với 80/20 các ngưỡng 80/60/40 vẫn hợp: ngưỡng tương đương của 50 và 30 cũ là khoảng
59–60 và 38–39 (`docs/semantic-scoring-comparison.md`).

```powershell
.venv\Scripts\python.exe -m ml.learn_score_weights
```

Kết quả ghi vào `backend/models/score_weights.json` (hệ thống đọc file này) và
`docs/score-weights-results.md`. Điểm ngữ nghĩa phụ thuộc vào mô hình embedding và cách
chia đoạn, nên file trọng số ghi kèm cấu hình đã học; hệ thống chỉ dùng khi cấu hình hiện
tại trùng, còn lại (kể cả cách dự phòng TF-IDF) dùng 60/40. Đặt `SCORE_WEIGHTS_ENABLED=0`
để bỏ qua file. Điểm tổng đổi khi áp dụng tỉ lệ mới, nên cần chạy lại
`ml.compare_semantic_scoring` để xem ba ngưỡng 80/60/40 bên dưới còn hợp không.

Trường hợp riêng: tin tuyển dụng không nêu công nghệ nào nên không nhận ra kỹ
năng nào thì `skill_score` không có ý nghĩa, khi đó `overall_score` lấy trọn
theo `semantic_score` thay vì bị kéo xuống oan.

Bốn mức hiển thị trên giao diện:

| Điểm tổng | Nhãn | Màu |
|---|---|---|
| Từ 80 | Rất phù hợp | Xanh lá |
| Từ 60 đến dưới 80 | Phù hợp | Xanh dương |
| Từ 40 đến dưới 60 | Phù hợp một phần | Vàng |
| Dưới 40 | Ít phù hợp | Xám |

Ngưỡng nằm ở `frontend/src/lib/matchScore.ts` và `SCORE_LEVELS` trong
`backend/app/match_explanation.py` (lời giải thích của LLM dùng cùng mức chữ).
Trước khi dùng điểm ngữ nghĩa chia đoạn, ngưỡng là 75/50/30. Chia đoạn làm điểm
tổng tăng khoảng 8 đến 10 điểm, nên ngưỡng được nâng theo bảng "Ngưỡng tương
đương" của `docs/semantic-scoring-comparison.md` (khoảng 83/60/40 với cả CV
tiếng Anh lẫn tiếng Việt), làm tròn thành 80/60/40 để số tin được gắn mỗi nhãn
giữ gần như trước.

## 6. Các trường hợp đã xử lý

| Trường hợp | Kết quả |
|---|---|
| CV chưa được trích xuất kỹ năng | Vẫn chấm được, `skill_score` bằng 0, điểm dựa vào phần ngữ nghĩa |
| CV có `processing_status` là `no_text` nhưng còn danh sách kỹ năng | Dùng danh sách kỹ năng làm văn bản đại diện cho CV |
| CV không có chữ và cũng không có kỹ năng | Cả ba điểm bằng 0, không báo lỗi |
| Tin tuyển dụng đã tạm dừng | Trả `404`, không chấm; tin cũng biến mất khỏi danh sách gợi ý |
| Tin của nhà tuyển dụng đang bị khóa | Xử lý giống tin đã tạm dừng |
| Tin không nêu kỹ năng nào | Điểm tổng lấy theo điểm ngữ nghĩa |
| Chấm lại một cặp CV và tin | Ghi đè bản ghi cũ, không tạo thêm bản ghi |
| Tải CV mới, xóa CV, trích xuất lại | Kết quả cũ bị xóa vì không còn đúng với nội dung CV |
| Tin đăng sau khi ứng viên đã tải CV | Được chấm bổ sung khi ứng viên mở tin hoặc làm mới gợi ý |
| Chấm điểm lúc tải CV gặp trục trặc | Bỏ qua trong một savepoint riêng, CV vẫn được lưu bình thường |

Mỗi cặp `cv_id` và `job_id` chỉ có đúng một bản ghi, ràng buộc bằng
`UniqueConstraint` trên bảng `job_matches`.

Ứng viên chỉ đụng được CV của chính mình: mọi endpoint đều lấy CV theo hồ sơ của
tài khoản đang đăng nhập, không nhận `cv_id` từ người gọi.

## 7. Giới hạn của cách làm hiện tại

- Kỹ năng nằm ngoài từ điển thì tin tuyển dụng không nhận ra, nên không vào
  `matched_skills` hay `missing_skills`.
- Điểm ngữ nghĩa so toàn văn CV với toàn văn tin, chưa tách riêng phần kinh
  nghiệm hay học vấn để so từng phần.
- Hệ thống chưa phân biệt kỹ năng bắt buộc và kỹ năng "là lợi thế", hai loại
  hiện có trọng số như nhau.
- Số năm kinh nghiệm, mức lương và địa điểm chưa được đưa vào điểm.
- Tỉ lệ điểm tổng chỉ học được từ nhãn thô "cùng ngành" (nhóm nghề của tin so với ngành
  của CV), chưa có đánh giá của người tuyển dụng nên chưa tối ưu cho mức phù hợp chi tiết
  trong cùng một ngành.
- Cột `explanation` do LLM viết khi ứng viên mở một tin, xem `docs/llm-explanation.md`.
- Tin nằm ngoài K tin gần nhất không có điểm, nên không hiện trong gợi ý dù
  điểm kỹ năng của nó có thể cao. Kết quả của các lần chấm trước vẫn được giữ.
- Mỗi lần xem gợi ý vẫn đọc toàn bộ tin đang tuyển để áp bộ lọc nhóm ngành;
  với hàng chục nghìn tin nên chuyển sang thư viện tìm kiếm vector chuyên dụng.

## 8. Hướng nâng cấp

Cột `model_name` cho phép so sánh kết quả của nhiều cách tính trên cùng một cặp
CV và tin. Khi thay cách tính mới, chỉ cần sửa `embedding.py` hoặc `matching.py`
và đổi tên phương pháp; phần API, database và giao diện không phải sửa.

Thứ tự dự kiến:

1. Đã làm: mô hình phân loại nhóm ngành cho CV, dùng để lọc trước khi chấm
   điểm ngữ nghĩa (`app/industry_filter.py`).
2. Đã làm: LLM sinh lời giải thích cho từng kết quả, ghi vào cột `explanation`
   (`docs/llm-explanation.md`).
3. Đã làm (cần chạy script để tạo file trọng số): học trọng số kết hợp `semantic_score` và
   `skill_score` từ dữ liệu (`ml/learn_score_weights.py`), thay cho tỉ lệ 60/40 chọn tay.
   Bước tiếp theo là học từ đánh giá thật của người tuyển dụng thay cho nhãn "cùng ngành".
