# Logical Reference Dimensions Specification (Phase 1)

**Tác giả:** Dũng (Đồng chủ trì cùng Lộc)  
**Dự án:** NYC Yellow Taxi Business Intelligence & Data Warehouse (Phase 1 - Modeling)  
**Tài liệu liên quan:** [Source Field Dictionary](source_field_dictionary.md), [Source Inventory](source_inventory.md), [Phúc's Metric Glossary](../phuc/metric_glossary.md)

---

## 1. Mục đích và Phạm vi thiết kế

Tài liệu này đặc tả thiết kế mức logic (Logical Design) cho 4 bảng chiều dữ liệu cốt lõi có nguồn gốc trực tiếp từ dữ liệu giao dịch và dữ liệu tham chiếu của NYC Taxi and Limousine Commission (TLC):
1. **`DimTaxiZone`** (Chiều Vùng Không gian / Địa lý Taxi)
2. **`DimVendor`** (Chiều Nhà cung cấp dịch vụ công nghệ TPEP)
3. **`DimRateCode`** (Chiều Loại biểu giá cước)
4. **`DimPaymentType`** (Chiều Phương thức thanh toán)

Thiết kế này tuân thủ phương pháp luận Kimball Star Schema, thiết lập các khóa thay thế (Surrogate Keys), bảo toàn khóa nghiệp vụ tự nhiên (Natural Business Keys), định nghĩa rõ ràng các hệ thống phân cấp (Hierarchies) và quy tắc xử lý ngoại lệ (Unknown/Missing Members) cho dữ liệu giai đoạn 2022–2023.

---

## 2. Chiều Địa lý Taxi Zone (`DimTaxiZone`)

### 2.1. Mục đích nghiệp vụ
Phục vụ toàn bộ các phân tích không gian và địa lý (Spatial Analysis), bao gồm:
* Thống kê sản lượng cuốc xe và doanh thu theo Quận (`Borough`) và Tiểu vùng (`Zone`) (Yêu cầu C2, C6).
* Phân tích các cặp tuyến đường phổ biến nhất (Top N Popular Routes) thông qua việc kết nối có thứ tự giữa điểm đón và điểm trả (Yêu cầu C7).
* Phân tích xu hướng biến động theo vùng dịch vụ (`service_zone`) (Yêu cầu E5).

### 2.2. Thiết kế Cấu trúc Logic

| Tên thuộc tính logic | Tên cột vật lý (`dds`) | Kiểu dữ liệu | Vai trò / Ràng buộc | Định nghĩa nghiệp vụ & Quy tắc chuẩn hóa |
|:---|:---|:---:|:---:|:---|
| **Taxi Zone Key** | `zone_key` | INTEGER | **Primary Key** (Surrogate) | Khóa thay thế ánh xạ từ `location_id` (`1–265`; `-1` cho giá trị thiếu/không hợp lệ). |
| **Location ID** | `location_id` | INTEGER | **Business Key** (Natural) | Mã định danh khu vực do NYC TLC ban hành (`1–265`, `-1` ở bản ghi mặc định). |
| **Borough Name** | `borough` | VARCHAR(50) | Attribute / Hierarchy Level | Tên quận chuẩn hóa: `Manhattan`, `Queens`, `Brooklyn`, `Bronx`, `Staten Island`, `EWR`, `Unknown`, `N/A`. |
| **Zone Name** | `zone_name` | VARCHAR(100) | Attribute / Hierarchy Level | Tên cụ thể của tiểu vùng/khu phố (ví dụ: `Upper East Side South`, `JFK Airport`). |
| **Service Zone** | `service_zone` | VARCHAR(50) | Attribute | Vùng dịch vụ taxi TLC quy định: `Yellow Zone`, `Boro Zone`, `Airports`, `EWR`, `N/A`. |
| **Has Geometry Flag** | `has_geometry` | BOOLEAN | Metadata Flag | Cờ đánh dấu vùng có polygon hình học trong Shapefile (`TRUE` cho ID `1–263`, `FALSE` cho ID `264`, `265` và `-1`). |
| **Unknown Member Flag** | `is_unknown_member` | BOOLEAN | Metadata Flag | Cờ phân biệt thành viên ngoại lệ `-1` (`TRUE`) với 265 mã TLC hợp lệ kể cả ID `264` (`FALSE`). |

### 2.3. Hệ thống phân cấp (Hierarchy)
$$\text{Borough} \longrightarrow \text{Zone} \longrightarrow \text{LocationID}$$

### 2.4. Quy tắc chuẩn hóa dữ liệu đặc thù & Giới hạn Shapefile (Đồng thuận OD-06)
* **Bảo toàn nguyên vẹn giá trị gốc của ID 264 và 265 từ `taxi_zone_lookup.csv` (khớp `stg_taxi_zones_cleaned` & `dim_taxi_zone`):**
  * `location_id = 264`: `borough = 'Unknown'`, `zone_name = 'N/A'`, `service_zone = 'N/A'`, `has_geometry = FALSE`, `is_unknown_member = FALSE`.
  * `location_id = 265`: `borough = 'N/A'`, `zone_name = 'Outside of NYC'`, `service_zone = 'N/A'`, `has_geometry = FALSE`, `is_unknown_member = FALSE`.
  * **Quy tắc hình học:** Tuyệt đối không tự vẽ thêm hoặc phỏng đoán polygon cho 264 và 265. Giữ nguyên để bảo toàn toàn vẹn khóa ngoại từ bảng Fact.
* **Bản ghi mặc định ngoại lệ (Missing Member `-1` - Phân biệt rõ với ID 264 bằng `zone_name` và `is_unknown_member`):**
  * `zone_key = -1`: Dành cho các cuốc xe có `PULocationID` hoặc `DOLocationID` bị `NULL` hoặc mang giá trị lỗi ngoài dải 1–265.
  * **Thuộc tính thành viên `-1`:** `location_id = -1`, `borough = 'Unknown'`, `zone_name = 'Unknown Zone'`, `service_zone = 'N/A'`, `has_geometry = FALSE`, `is_unknown_member = TRUE` (phân biệt tường minh với ID 264 qua cờ `is_unknown_member = TRUE` và tên vùng `'Unknown Zone'`).

### 2.5. Cơ chế Role-Playing với Fact
Bảng `DimTaxiZone` đóng 2 vai trò độc lập (Role-Playing Dimension) khi kết nối với `FactYellowTaxiTrip`:
1. **Pickup Taxi Zone Role:** Khóa ngoại `PickupTaxiZoneKey` trong Fact nối với `DimTaxiZone.TaxiZoneKey`.
2. **Dropoff Taxi Zone Role:** Khóa ngoại `DropoffTaxiZoneKey` trong Fact nối với `DimTaxiZone.TaxiZoneKey`.

---

## 3. Chiều Nhà cung cấp dịch vụ công nghệ (`DimVendor`)

### 3.1. Mục đích nghiệp vụ
Hỗ trợ phân tích thị phần, sản lượng chuyến đi và doanh thu cước giữa các đơn vị cung cấp giải pháp công nghệ trên xe taxi (Yêu cầu C2, E2, E3).

### 3.2. Thiết kế Cấu trúc Logic

| Tên thuộc tính logic | Tên cột logic | Kiểu dữ liệu | Vai trò / Ràng buộc | Định nghĩa nghiệp vụ & Quy tắc chuẩn hóa |
|:---|:---|:---:|:---:|:---|
| **Vendor Key** | `vendor_key` | INTEGER | **Primary Key** (Surrogate) | Khóa thay thế duy nhất cho từng nhà cung cấp (`1, 2, 5, 6, -1`). |
| **Vendor ID** | `vendor_id` | INTEGER | **Business Key** (Natural) | Mã nhà cung cấp thô từ dữ liệu nguồn (`1, 2, 5, 6`, `-1` cho bản ghi mặc định). |
| **Vendor Name** | `vendor_name` | VARCHAR(100) | Attribute | Tên pháp nhân đầy đủ theo quy định của TLC. |
| **Vendor Short Name**| `vendor_short_name`| VARCHAR(50) | Attribute | Tên viết tắt thông dụng trong ngành: `CMT`, `VeriFone / Curb / VTS`, `Code 5`, `Code 6`, `Unknown`. |

### 3.3. Dữ liệu thành viên chuẩn (Standard Dimension Members - Đồng bộ `dim_vendor.sql`, OD-04)

| `vendor_key` | `vendor_id` | `vendor_name` | `vendor_short_name` | Ghi chú & Nguồn gốc |
|:---:|:---:|:---|:---|:---|
| `1` | `1` | Creative Mobile Technologies, LLC | CMT | Nhà cung cấp thiết bị công nghệ TPEP chính thức. |
| `2` | `2` | VeriFone Inc. | VeriFone / Curb / VTS | Nhà cung cấp thiết bị công nghệ TPEP chính thức. Thống nhất tên gọi theo QĐ9 của Phúc. |
| `5` | `5` | Unknown Vendor (Code 5) | Code 5 | Xuất hiện ở 143 dòng (01–09/2022). Giữ mã gốc theo OD-04, chưa có tên chính thức trong từ điển TLC 2022–2023. |
| `6` | `6` | Unknown Vendor (Code 6) | Code 6 | Xuất hiện ở 68.269 dòng (2022–2023). Giữ mã gốc theo OD-04, thuộc khối thiếu metadata, chưa có tên trong từ điển TLC. |
| `-1` | `-1` | Missing / Unknown Vendor | Unknown | Giá trị mặc định khi mã bị NULL hoặc mang giá trị lỗi khác ngoài danh mục `{1, 2, 5, 6}`. |

---

## 4. Chiều Loại biểu giá (`DimRateCode`)

### 4.1. Mục đích nghiệp vụ
Phân tích cơ cấu chuyến đi theo loại hình dịch vụ (chuẩn nội đô, sân bay JFK/Newark, ngoại thành, đàm phán) và so sánh tỷ lệ tiền tip, cự ly và tốc độ trung bình theo từng loại biểu phí (Yêu cầu C5, E1).

### 4.2. Thiết kế Cấu trúc Logic

| Tên thuộc tính logic | Tên cột logic | Kiểu dữ liệu | Vai trò / Ràng buộc | Định nghĩa nghiệp vụ & Quy tắc chuẩn hóa |
|:---|:---|:---:|:---:|:---|
| **Rate Code Key** | `RateCodeKey` | INTEGER | **Primary Key** (Surrogate) | Khóa thay thế duy nhất cho từng loại biểu giá. |
| **Rate Code ID** | `RatecodeID` | INTEGER | **Business Key** (Natural) | Mã loại biểu giá thô từ dữ liệu nguồn (1, 2, 3, 4, 5, 6, 99). |
| **Rate Description** | `RateDescription`| VARCHAR(100) | Attribute | Tên loại biểu giá theo từ điển chính thức của TLC. |
| **Rate Category** | `RateCategory` | VARCHAR(50) | Attribute | Nhóm phân loại: `Standard`, `Airport`, `Out of Town`, `Negotiated`, `Special`. |
| **Is Flat Fare Flag** | `IsFlatFare` | BOOLEAN | Attribute Flag | Đánh dấu cuốc xe áp dụng giá cước cố định (Ví dụ: JFK flat fare = TRUE). |

### 4.3. Dữ liệu thành viên chuẩn (Standard Dimension Members - Đồng bộ `dim_rate_code.sql`, OD-05)

| `rate_code_key` | `rate_code_id` | `rate_description` | `rate_category` | `is_flat_fare` |
|:---:|:---:|:---|:---|:---:|
| `1` | `1` | Standard rate | Standard | FALSE |
| `2` | `2` | JFK | Airport | TRUE |
| `3` | `3` | Newark | Airport | FALSE |
| `4` | `4` | Nassau or Westchester | Out of Town | FALSE |
| `5` | `5` | Negotiated fare | Negotiated | FALSE |
| `6` | `6` | Group ride | Special | FALSE |
| `99` | `99` | Special / Flexible Rate (99) | Special | FALSE |
| `-1` | `-1` | Missing / Unknown Rate Code | Unknown | FALSE |

*(Lưu ý: RatecodeID = 99 có 347.274 dòng trong dữ liệu thực tế, được tách riêng thành thành viên độc lập `RateCodeKey = 99` theo quyết định OD-05, không gộp vào `-1`).*

---

## 5. Chiều Phương thức thanh toán (`DimPaymentType`)

### 5.1. Mục đích nghiệp vụ
Theo dõi số lượng và tỷ trọng các kênh thanh toán theo khu vực và thời gian (Yêu cầu C3). Quan trọng nhất là phục vụ bài toán **lọc điều kiện chuẩn xác cho tỷ lệ tiền boa (Tip Ratio - Yêu cầu E1)**, đảm bảo chỉ tính tip ratio trên các giao dịch thẻ tín dụng.

### 5.2. Thiết kế Cấu trúc Logic (Đồng bộ `dim_payment_type.sql` — Phase 3)

| Tên thuộc tính logic | Tên cột vật lý (`dds`) | Kiểu dữ liệu | Vai trò / Ràng buộc | Định nghĩa nghiệp vụ & Quy tắc chuẩn hóa |
|:---|:---|:---:|:---:|:---|
| **Payment Type Key** | `payment_type_key` | INTEGER | **Primary Key** (Surrogate) | Khóa thay thế duy nhất cho từng phương thức thanh toán (`0–6, -1`). |
| **Payment Type ID** | `payment_type_id` | INTEGER | **Business Key** (Natural) | Mã phương thức thanh toán thô từ dữ liệu nguồn (`0–6`, `-1` ở bản ghi mặc định). |
| **Payment Description**| `payment_description`| VARCHAR(100) | Attribute | Mô tả chuẩn hóa phương thức thanh toán theo TLC. |
| **Payment Group** | `payment_group` | VARCHAR(50) | Attribute / Hierarchy | Nhóm thanh toán cấp cao: `Electronic`, `Cash`, `Non-Revenue`, `Exception`, `Unknown`. |

*(Lưu ý đồng bộ Phase 3: Cột `AllowsElectronicTip` (`allows_electronic_tip`) đã được lược bỏ khỏi `dds.dim_payment_type` để tinh gọn schema vì điều kiện lọc tip điện tử đã được tiền tính toán trực tiếp trên cờ `is_valid_for_tip_ratio` của bảng Fact và bộ lọc `payment_type_id = 1`.)*

### 5.3. Dữ liệu thành viên chuẩn (Standard Dimension Members - Đồng bộ `dim_payment_type.sql`, OD-03)

| `payment_type_key` | `payment_type_id` | `payment_description` | `payment_group` | Ý nghĩa phân tích & Bằng chứng nguồn |
|:---:|:---:|:---|:---|:---|
| `0` | `0` | Code 0 (Chưa có từ điển TLC) | Unknown | **Thêm theo OD-03:** Chiếm 2.677.659 dòng (3,43%), trùng khối thiếu metadata; giữ mã gốc riêng, không gộp vào `-1`. |
| `1` | `1` | Credit card | Electronic | Kênh thanh toán duy nhất có ghi nhận tiền boa (`tip_amount`). Cơ sở tính Tip Ratio (`is_valid_for_tip_ratio`). |
| `2` | `2` | Cash | Cash | Tiền mặt; tiền boa không được ghi nhận trong hệ thống (luôn = 0.00). |
| `3` | `3` | No charge | Non-Revenue | Chuyến đi miễn phí / không thu cước. |
| `4` | `4` | Dispute | Exception | Giao dịch tranh chấp hoặc có khiếu nại cước. |
| `5` | `5` | Unknown | Exception | Phương thức thanh toán không xác định từ thiết bị. |
| `6` | `6` | Voided trip | Exception | Cuốc xe bị hủy sau khi bật đồng hồ (giữ thành viên chuẩn TLC dù thực tế ít xuất hiện). |
| `-1` | `-1` | Missing / Invalid Payment Type | Unknown | Dành riêng cho các trường hợp giá trị NULL hoặc lỗi ngoài dải mã `0–6`. |

---

## 6. Tổng kết Mối quan hệ với Bảng Fact (`FactYellowTaxiTrip`)

```
   +-------------------+              +-------------------------+
   |    DimVendor      |              |   DimTaxiZone (Pickup)  |
   +-------------------+              +-------------------------+
   | PK  VendorKey     |1            1| PK  TaxiZoneKey         |
   +-------------------+              +-------------------------+
             |                                     |
             |           +---------------------+   |
             +---------> | FactYellowTaxiTrip  | <-+ (PickupTaxiZoneKey)
             |           +---------------------+   |
             |           | FK VendorKey        |   |
             |           | FK RateCodeKey      |   |
             |           | FK PaymentTypeKey   |   |
             |           | FK PickupTaxiZoneKey|   |
             |           | FK DropoffTaxiZoneKy| <-+ (DropoffTaxiZoneKey)
             |           | FK PickupDateKey    |   |
             |           | FK DropoffDateKey   |   |
             |           | ... Measures ...    |   |
             |           +---------------------+   |
             |                      |              |
   +-------------------+            | 1            |
   |   DimRateCode     |1           |              |
   +-------------------+------------+              |
   | PK  RateCodeKey   |                           |
   +-------------------+                           |
             |                                     |
   +-------------------+                           |
   |  DimPaymentType   |1                          |
   +-------------------+---------------------------+
   | PK PaymentTypeKey |
   +-------------------+
```

Tài liệu này hoàn tất phần trách nhiệm của **Dũng** về thiết kế các chiều chuẩn tham chiếu và bằng chứng dữ liệu nguồn, làm đầu vào trực tiếp để **Lộc** thiết kế cấu trúc `FactYellowTaxiTrip` và vẽ sơ đồ `dds_logical_model.drawio`.

