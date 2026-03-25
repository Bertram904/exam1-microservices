# Sequence Diagrams (Mermaid)

## 1) Customer đăng nhập → tìm kiếm → xem chi tiết → xem comment

```mermaid
sequenceDiagram
autonumber
actor Customer as Customer (Browser/User)
participant FE as Web UI (Vanilla JS)
participant CS as Customer Service (Django/DRF)
participant LS as Laptop Service (Django/DRF)
participant MS as Mobile Service (Django/DRF)
participant RS as Recommendation & Review Service

Customer ->> FE: Nhập email/password
FE ->> CS: POST /api/auth/login {email, password}
CS -->> FE: 200 {access_token, user_profile}

Customer ->> FE: Nhập từ khóa search
FE ->> CS: GET /api/products/search?q=...
CS ->> LS: GET /api/catalog/laptops/search?q=...
CS ->> MS: GET /api/catalog/mobiles/search?q=...
LS -->> CS: 200 laptops[] (id, name, price, short_specs)
MS -->> CS: 200 mobiles[] (id, name, price, short_specs)
CS -->> FE: 200 {results_laptops, results_mobiles}

Customer ->> FE: Click sản phẩm (Laptop/Mobile)
alt Product type = Laptop
  FE ->> CS: GET /api/products/laptop/{id}
  CS ->> LS: GET /api/catalog/laptops/{id}
  LS -->> CS: 200 laptop_detail
else Product type = Mobile
  FE ->> CS: GET /api/products/mobile/{id}
  CS ->> MS: GET /api/catalog/mobiles/{id}
  MS -->> CS: 200 mobile_detail
end

FE ->> CS: (trong màn chi tiết) Lấy comment/rating
CS ->> RS: GET /api/reviews?product_type=...&product_id=...
RS -->> CS: 200 {rating_summary, comments[]}
CS -->> FE: 200 {product_detail, rating_summary, comments[]}
```

## 2) Customer thêm vào giỏ hàng → Recommendation trả về gợi ý

```mermaid
sequenceDiagram
autonumber
actor Customer as Customer (Browser/User)
participant FE as Web UI
participant CS as Customer Service (Django/DRF)
participant RS as Recommendation & Review Service
participant LS as Laptop Service (Django/DRF)
participant MS as Mobile Service (Django/DRF)

Customer ->> FE: Chọn sản phẩm + số lượng
FE ->> CS: POST /api/cart/items
Note right of FE: Kèm `JWT` từ login
CS -->> FE: 200 {cart_summary}

Note over CS,RS: Khi cart thay đổi, gọi recommendation để trả gợi ý ngay
CS ->> RS: POST /api/recommendations
Note right of CS: {user_id, cart_items[], context="cart_add"}

RS ->> RS: Load signals\n(view history / purchase history)\n(Redis/Mongo)
RS ->> RS: Compute cross-category recommendations\n(Laptop <-> Mobile)

alt RS cần dữ liệu Laptop
  RS ->> LS: GET /api/catalog/laptops/bulk {ids...}
  LS -->> RS: 200 recommended_laptops[]
end

alt RS cần dữ liệu Mobile
  RS ->> MS: GET /api/catalog/mobiles/bulk {ids...}
  MS -->> RS: 200 recommended_mobiles[]
end

RS -->> CS: 200 {recommendations[]}
CS -->> FE: 200 {cart_summary, recommendations[]}
Customer ->> FE: Xem danh sách gợi ý
```

