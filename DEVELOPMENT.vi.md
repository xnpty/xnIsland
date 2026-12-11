# Dựng xnIsland

[English](DEVELOPMENT.md) · [Tiếng Việt](DEVELOPMENT.vi.md)

## Dựng và phát hành

Công cụ đóng gói cần bản ứng dụng đầu vào được hỗ trợ. Đặt repository, phiên bản và số build trong `update_config.json`, sau đó chạy:

```sh
python3 build_local.py --source /path/to/input.app
python3 release.py
```

Thư mục `dist/` chứa `xnIsland.dmg`, `xnIsland.zip`, `app.json`, `SHA256SUMS` và ghi chú phát hành. DMG dùng để cài đặt; trình cập nhật trong ứng dụng dùng ZIP.

Để tải bản phát hành lên repository đã có, sau khi đăng nhập GitHub CLI:

```sh
python3 release.py --publish
```

Lần đầu phát hành, commit dự án, tạo tag phiên bản rồi chạy `python3 publish.py`. Công cụ sẽ tạo repository công khai nếu chưa có, đẩy mã nguồn cùng tag và tải lên bản phát hành đã chuẩn bị. Repository công khai cho phép ứng dụng tải cập nhật mà không cần đăng nhập.

Khóa ký cập nhật được lưu riêng tại `.keys/update.ed25519` và loại khỏi Git. Giữ bản sao riêng để ký các bản cập nhật tiếp theo. Khóa công khai được nhúng vào mỗi bản cài.

Bản dựng dùng chữ ký cục bộ. WeatherKit cần chứng chỉ và hồ sơ cấp quyền của tài khoản phát triển. Giao diện chưa được kiểm tra trong môi trường chạy công cụ.

Icon do người phát triển cung cấp, lưu tại [Assets/AppIcon.png](Assets/AppIcon.png).
