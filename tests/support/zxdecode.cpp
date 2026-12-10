// SPDX-FileCopyrightText: 2026 Jeff Marder
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Test support: read one QR code from a grayscale image with ZXing, the
// reader behind KDE's own scanner. Input on stdin: a line "WIDTH HEIGHT",
// then WIDTH*HEIGHT bytes of luminance. Prints the decoded bytes and exits
// 0, or exits 1 when no code is found.

#include <ZXing/ReadBarcode.h>

#include <cstdio>
#include <vector>

int main()
{
    int w = 0, h = 0;
    if (std::scanf("%d %d", &w, &h) != 2 || w <= 0 || h <= 0 || std::fgetc(stdin) != '\n')
        return 2;
    std::vector<unsigned char> pixels(static_cast<size_t>(w) * h);
    if (std::fread(pixels.data(), 1, pixels.size(), stdin) != pixels.size())
        return 2;
    ZXing::ImageView image(pixels.data(), w, h, ZXing::ImageFormat::Lum);
    ZXing::ReaderOptions options;
    options.setFormats(ZXing::BarcodeFormat::QRCode);
    auto result = ZXing::ReadBarcode(image, options);
    if (!result.isValid())
        return 1;
    const auto &bytes = result.bytes();
    std::fwrite(bytes.data(), 1, bytes.size(), stdout);
    return 0;
}
