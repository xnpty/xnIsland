# xnIsland

**Dynamic Island, ngay trên máy Mac của bạn.**

[English](README.md) · Tiếng Việt

<img src="Assets/AppIcon.png" alt="Biểu tượng xnIsland" width="160">

Điều khiển nhạc, xem sóng âm, pin, thời tiết và các hoạt động ngay tại notch trên máy Mac.

- Tiếng Anh và tiếng Việt, với menu **EN / VI** ghi nhớ lựa chọn.
- Icon ứng dụng theo ảnh bạn chọn; biểu tượng thanh menu đơn sắc theo giao diện macOS.
- Chỉ chạy một phiên ứng dụng; đã xóa Portal khỏi sidebar cài đặt.
- License mặc định **`anhtai`**, không giới hạn thời gian sử dụng.
- Cập nhật qua GitHub Releases, kiểm tra bằng chữ ký Ed25519.
- Yêu cầu macOS 26 trở lên, hỗ trợ Intel và Apple silicon.

## Cài đặt

1. [Tải xnIsland.dmg](https://github.com/xnpty/xnIsland/releases/latest/download/xnIsland.dmg).
2. Mở DMG và kéo **xnIsland.app** vào **Applications**.
3. Mở xnIsland và cấp các quyền cần thiết cho tính năng bạn sử dụng.

Để đổi ngôn ngữ, bấm chuột phải vào icon xnIsland trên thanh menu rồi chọn **EN / VI**. Ứng dụng tự mở lại để áp dụng lựa chọn.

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
