import os
import base64
import re
from bs4 import BeautifulSoup, element
import requests
import json
import html
from hashlib import md5
import random
import locale
import html as html_module
import time
import hashlib


# Set your own appid/appkey.
appid = "20241214002228205"
appkey = "_vQiw6nxcpqid4e78gDS"

# For list of language codes, please refer to `https://api.fanyi.baidu.com/doc/21`
from_lang = "zh"
to_lang = "en"
API_URL = "https://fanyi-api.baidu.com/api/trans/sdk/picture"
# Use HTTPS endpoint as per official documentation
endpoint = "https://fanyi-api.baidu.com"
path = "/api/trans/vip/translate"
url = endpoint + path
CUID = "APICUID"
MAC = "mac"
VERSION = 3
PASTE = 1  # 图片贴合类型: 0 - 关闭文字贴合 1 - 返回整图贴合 2 - 返回块区贴合
NEED_INTERVENE = 0  # 是否需要使用自定义术语库干预


# Function to make MD5 hash
def make_md5(s, encoding="utf-8"):
    return md5(s.encode(encoding)).hexdigest()


def generate_sign(image_data, appid, salt, appkey):
    """生成签名"""
    sign_str = f"{appid}{hashlib.md5(image_data).hexdigest()}{salt}{CUID}{MAC}{appkey}"
    return hashlib.md5(sign_str.encode()).hexdigest()


def translate_image(image_path):
    """调用百度翻译API进行图片翻译"""
    with open(image_path, "rb") as image_file:
        image_data = image_file.read()

    # 生成随机数
    salt = str(int(time.time()))

    # 生成签名
    sign = generate_sign(image_data, appid, salt, appkey)

    # 构建请求参数
    params = {
        "from": from_lang,
        "to": to_lang,
        "appid": appid,
        "salt": salt,
        "cuid": CUID,
        "mac": MAC,
        "version": VERSION,
        "paste": PASTE,
        "sign": sign,
        "needIntervene": NEED_INTERVENE,
    }

    # 发送POST请求
    files = {"image": (os.path.basename(image_path), image_data, "multipart/form-data")}
    response = requests.post(API_URL, params=params, files=files)

    if response.status_code == 200:
        result = response.json()

        if "error_code" in result and result["error_code"] != 0:

            if "data" in result and "pasteImg" in result["data"]:
                paste_img_base64 = result["data"]["pasteImg"]
                print(f"Base64 data length: {len(paste_img_base64)}")  # 添加日志输出
                output_image_path = save_paste_image(paste_img_base64, image_path)
                return output_image_path
            else:
                print("No translated image returned.")
                return None
            return None
        else:
            print("Translation successful!")
            if "data" in result and "pasteImg" in result["data"]:
                paste_img_base64 = result["data"]["pasteImg"]
                # 添加日志输出
                output_image_path = save_paste_image(paste_img_base64, image_path)
                return output_image_path
            else:
                print("No translated image returned.")
                return None
    else:
        print(f"HTTP Error: {response.status_code}")
        return None


def save_paste_image(paste_img_base64, original_image_path):
    """Save the base64 encoded translated image to a file."""
    try:
        img_data = base64.b64decode(paste_img_base64)
        output_image_name = f"translated_{os.path.basename(original_image_path)}"
        pic_folder = "pic"  # 指定图片保存目录
        os.makedirs(pic_folder, exist_ok=True)  # 确保目录存在
        output_image_path = os.path.join(pic_folder, output_image_name)
        with open(output_image_path, "wb") as img_file:
            img_file.write(img_data)
        print(f"Translated image saved to {output_image_path}")
        return output_image_path
    except Exception:
        print(f"Error saving translated image")
        return None


# Function to translate text using Baidu Translate API
def baidu_translate(query, app_id, secret_key):
    if not query.strip():
        print("Error: Query is empty or contains only whitespace.")
        return None

    # Ensure query is UTF-8 encoded
    query = query.strip()

    # Generate salt and sign
    salt = str(random.randint(32768, 65536))
    sign_str = app_id + query + salt + secret_key
    sign = make_md5(sign_str)

    # Prepare payload for POST request
    payload = {"q": query, "from": from_lang, "to": to_lang, "appid": app_id, "salt": salt, "sign": sign}

    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    try:
        # Use data instead of params for POST request
        response = requests.post(url, data=payload, headers=headers)
        result = response.json()
        if "trans_result" in result and len(result["trans_result"]) > 0:
            return result["trans_result"][0]["dst"]
        elif "error_code" in result:
            print(f"Error in translation API response: {result['error_code']} - {result.get('error_msg', 'Unknown error')}")
            return None
        else:
            print("Unexpected response format from translation API.")
            return None
    except Exception:
        print(f"Error calling translation API")
        return None


def download_base64_image(base64_data, image_format, pic_folder, filename):
    try:
        if image_format == "svg+xml":
            image_format = "svg"
        image_data = base64.urlsafe_b64decode(base64_data)
        file_name = os.path.join(pic_folder, f"{filename}.{image_format}")
        with open(file_name, "wb") as image_file:
            image_file.write(image_data)
        return os.path.basename(file_name)  # 返回文件名
    except (base64.binascii.Error, FileNotFoundError):

        return None


def baseparser(html_content, pic_folder):
    soup = BeautifulSoup(html_content, "html.parser")
    image_matches = []
    processed_base64 = set()  # 添加一个集合来跟踪已处理的Base64数据

    # 查找特定的div
    specific_divs = soup.find_all("div", class_="sku-module-wrapper sku-prop-module")
    for div in specific_divs:
        # 查找div中的style属性
        if div.has_attr("style"):
            style = div["style"]
            matches = re.findall(r"url\(data:image/(.*?);base64,(.*?)\)", style)
            for match in matches:
                image_matches.append((match, div))

    for tag in soup.find_all(lambda t: t.has_attr("style") or (t.name == "img" and t.has_attr("src"))):
        if tag.has_attr("style"):
            style = tag["style"]
            matches = re.findall(r"url\(data:image/(.*?);base64,(.*?)\)", style)
            for match in matches:
                image_matches.append((match, tag))
        elif tag.name == "img" and tag.has_attr("src"):
            src = tag["src"]
            if src.startswith("data:image/"):
                matches = re.findall(r"data:image/(.*?);base64,(.*)", src)
                for match in matches:
                    image_matches.append((match, tag))

    # 查找所有 <style> 标签
    for style_tag in soup.find_all("style"):
        style_content = style_tag.string or ""
        matches = re.findall(r"url\(data:image/(.*?);base64,(.*?)\)", style_content)
        for match in matches:
            image_matches.append((match, style_tag))

    # 查找所有 <meta> 标签
    for meta_tag in soup.find_all("meta"):
        meta_content = meta_tag.string or ""
        matches = re.findall(r"url\(data:image/(.*?);base64,(.*?)\)", meta_content)
        for match in matches:
            image_matches.append((match, meta_tag))

    # 这里开始处理图片
    for index, ((image_format, base64_data), tag) in enumerate(image_matches):
        if base64_data in processed_base64:  # 检查是否已处理
            continue  # 如果已处理，则跳过
        processed_base64.add(base64_data)  # 添加到已处理的集合中

        try:
            file_name = download_base64_image(base64_data, image_format, pic_folder, f"baseimage_{index + 1}")

            if file_name:
                local_path = os.path.join(pic_folder, file_name).replace("\\", "/")
                # 替换HTML内容中的Base64编码为本地图片路径
                base64_pattern = re.escape(f"data:image/{image_format};base64,{base64_data}")

                if isinstance(tag, element.Tag) and tag.has_attr("style"):
                    tag["style"] = re.sub(base64_pattern, f"url('{local_path}')", tag["style"])
                elif isinstance(tag, element.Tag) and tag.name == "img":
                    tag["src"] = local_path
                elif isinstance(tag, element.Tag) and tag.name == "div":
                    tag["src"] = local_path

        except (base64.binascii.Error, FileNotFoundError) as e:
            print(f"Error processing image {index + 1}: {e}. Removing this image from HTML.")
            # 移除无法解码的Base64图片元素
            if isinstance(tag, element.Tag):
                if tag.has_attr("style"):
                    tag["style"] = re.sub(re.escape(f"data:image/{image_format};base64,{base64_data}"), "", tag["style"])
                    if not tag["style"].strip():
                        del tag["style"]  # 如果样式为空，则删除样式属性
                elif tag.name == "img":
                    tag.decompose()  # 移除整个img标签

    return html_content


def download_images(download_links, pic_folder):
    for url, file_name in download_links:
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()  # 检查请求是否成功
            with open(file_name, "wb") as file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:  # 过滤掉保持连接的空chunk
                        file.write(chunk)
            print(f"Downloaded: {file_name}")
        except requests.RequestException as e:
            print(f"Failed to download {url}: {e}")


def download_image(url, pic_folder):
    try:
        headers = {"User-Agent": "Mozilla/5.0 ...", "Referer": "https://detail.1688.com"}
        response = requests.get(url, headers=headers, stream=True)
        response.raise_for_status()
        file_extension = os.path.splitext(url)[1].lower()
        file_name = os.path.join(pic_folder, f"urlimage_{md5(url.encode()).hexdigest()}{file_extension}")
        with open(file_name, "wb") as image_file:
            for chunk in response.iter_content(1024):
                if chunk:
                    image_file.write(chunk)
        print(f"Downloaded URL image: {url} -> {file_name}")
        return file_name
    except Exception as e:
        print(f"[single] Error downloading URL image {url}: {e}")
        return None


def replace_remote_image_paths(html_content, pic_folder):
    soup = BeautifulSoup(html_content, "html.parser")
    content_detail_div = soup.select_one("div.detail-description-content.fd-editor#detailContentContainer")

    if not content_detail_div:
        print("No content detail found.")
        return html_content

    url_to_local_path = {}

    for img in content_detail_div.find_all("img"):
        src = img.get("data-lazyload-src") or img.get("data-sf-original-src") or img.get("src")
        if src and not src.startswith("data:image/"):
            clean_uri = re.sub(r"\?.*$", "", src)
            if clean_uri not in url_to_local_path:
                local_path = download_image(clean_uri, pic_folder)
                if local_path:
                    # 尝试翻译图片中的文本
                    translated_image_path = translate_image(local_path)
                    if translated_image_path:
                        local_path = translated_image_path  # 使用翻译后的图片
                    url_to_local_path[clean_uri] = local_path
                    img["original_src"] = clean_uri

    print("Extracted image URLs and local paths:")
    for original_url, local_path in url_to_local_path.items():
        print(f"{original_url} -> {local_path}")

    for img in content_detail_div.find_all("img"):
        original_src = img.get("original_src")
        if original_src and original_src in url_to_local_path:
            local_path = url_to_local_path[original_src]
            img["src"] = os.path.relpath(local_path, start=os.path.dirname(pic_folder)).replace("\\", "/")
            del img["original_src"]

    updated_html_content = str(soup)
    return updated_html_content


def extract_and_translate_text(html_content, appid, appkey):
    soup = BeautifulSoup(html_content, "html.parser")
    content_detail_div = soup.select_one("div.content-detail")

    if not content_detail_div:
        print("No content detail found for text extraction.")
        return html_content

    # 提取所有非图片的文本
    text_elements = content_detail_div.find_all(["p", "span", "strong"], recursive=True)
    text_dict = {}
    for element in text_elements:
        if element.string and not element.find_parent("img"):
            key = str(element)
            translated_text = baidu_translate(element.get_text(strip=True), appid, appkey)
            if translated_text:
                text_dict[key] = translated_text
            else:
                text_dict[key] = element.get_text(strip=True)
                print(element.get_text(strip=True))

    # 替换原始HTML中的文本
    for key, translated_text in text_dict.items():
        element = BeautifulSoup(key, "html.parser")
        element.string.replace_with(translated_text)
        html_content = html_content.replace(key, str(element))

    return html_content


# 初始化列表和变量
list_1 = []  # 头图URI
list_3 = []  # 详情图URI
list_5 = []  # 最终下载链接
download_links = []
sizes = []  # 尺寸选项
colors = []  # 色卡名称
current_directory = os.getcwd()
html_file_name = "2025_4_16 22：51：09).html"
file_path = os.path.join(current_directory, html_file_name)

with open(file_path, "r", encoding="utf-8") as file:
    html_content = file.read()

soup = BeautifulSoup(html_content, "html.parser")

# 创建图片保存目录
pic_folder = "pic"
os.makedirs(pic_folder, exist_ok=True)

# 爬取标题
title_div = soup.find("div", class_="title-text")
product_title = title_div.get_text(strip=True) if title_div else "No Title Found"

# 翻译
if product_title != "No Title Found":
    product_title = baidu_translate(product_title, appid, appkey)

else:
    print("Product title is not available for translation.")

# 爬取价格
price_div = soup.find("div", class_="price-box")
if price_div:
    price_elements = price_div.find_all("strong")
    product_price = "".join([element.get_text(strip=True) for element in price_elements])
else:
    # 如果没有找到 price-box，则尝试寻找 <span class="price-text">
    price_span = soup.find("span", class_="price-text")
    if price_span:
        # 合并所有 <strong> 标签中的文本
        strong_elements = price_span.find_all("strong")
        product_price = "".join([element.get_text(strip=True) for element in strong_elements])
    else:
        product_price = "Price Not Found"
# 或者使用locale模块来解析货币字符串（推荐方法）
try:
    # 尝试将字符串转换为浮点数，同时处理货币符号和千位分隔符
    float_price = locale.atof(product_price)
except ValueError:
    # 如果转换失败，则可能是价格未找到
    float_price = 0.0

# 现在将价格乘以0.7
product_price = float_price * 0.7
product_price = str(round(product_price, 2))

# 提取完整的带HTML格式的content-detail并保存为字符串
content_detail_div = soup.select_one("div.detail-description-content.fd-editor#detailContentContainer")

if content_detail_div:
    # 删除所有的 table 元素
    for table in content_detail_div.find_all("table"):
        table.decompose()  # 从树中完全移除 table 及其内容

    content_detail_html = str(content_detail_div)  # 将处理后的 BeautifulSoup 对象转换为字符串
    content_detail_html = html.unescape(content_detail_html)  # 清理HTML，移除多余的转义字符，但保留换行符


else:
    content_detail_html = "Content Detail Not Found"

content_detail_html = replace_remote_image_paths(content_detail_html, pic_folder)
content_detail_html = extract_and_translate_text(content_detail_html, appid, appkey)


def head_image(soup, pic_folder):
    """扫描 img-list-wrapper 并下载头图，然后翻译并替换"""
    list_1 = []
    count = 1
    div_elements = soup.find_all("div", class_="img-list-wrapper")

    for div in div_elements:
        img_elements = div.find_all("img", class_="detail-gallery-img")
        for img in img_elements:
            src_attr = img.get("data-sf-original-src") or img.get("src")
            if src_attr and "base64" in src_attr:
                # 解析 base64 图片
                header, encoded = src_attr.split(",", 1)
                image_format = header.split("/")[1].split(";")[0]  # 获取图片格式
                filename = f"C_{count}"
                file_path = download_base64_image(encoded, image_format, pic_folder, filename)
                if file_path:
                    # 翻译图片, 传入完整路径
                    translated_image_path = translate_image(os.path.join(pic_folder, file_path))
                    if translated_image_path:
                        # 重命名翻译后的图片为原始文件名
                        os.replace(translated_image_path, os.path.join(pic_folder, file_path))  # 关键更改：重命名，使用完整路径
                        list_1.append(file_path)  # 使用原始文件路径
                    else:
                        list_1.append(file_path)  # 如果翻译失败，保留原图
                    count += 1
            else:
                # 查找变量指定的 base64 数据
                match = re.search(r"var\(--sf-img-(\d+)\)", str(img))
                if match:
                    var_name = f"--sf-img-{match.group(1)}"
                    # 查找 <style> 标签中对应的 base64 数据
                    style_tag = soup.find("style")
                    if style_tag:
                        restr = rf"{var_name}:\s*url\(\s*\"(data:image/[^;]+;base64,[^)]+)\"\s*\)"
                        base64_match = re.search(restr, style_tag.string)
                        if base64_match:
                            base64_data = base64_match.group(1)
                            header, encoded = base64_data.split(",", 1)
                            image_format = header.split("/")[1].split(";")[0]  # 获取图片格式
                            filename = f"C_{count}"
                            file_path = download_base64_image(encoded, image_format, pic_folder, filename)
                            if file_path:
                                # 翻译图片,传入完整路径
                                translated_image_path = translate_image(os.path.join(pic_folder, file_path))
                                if translated_image_path:
                                    # 重命名翻译后的文件
                                    os.replace(translated_image_path, os.path.join(pic_folder, file_path))  # 关键更改：重命名，使用完整路径
                                    list_1.append(file_path)  # 使用原始文件路径
                                else:
                                    list_1.append(file_path)  # 如果翻译失败，保留原图
                                count += 1

    return list_1


list_1 = head_image(soup, pic_folder)


list_1 = head_image(soup, pic_folder)

# 爬取尺寸选项
size_options = soup.find_all("div", class_="sku-item-name")
for size_option in size_options:
    original_size = size_option.get_text(strip=True)
    # 调用百度翻译API进行翻译
    translated_size = baidu_translate(original_size, appid, appkey)
    # 如果翻译成功，添加翻译后的结果；否则添加原始文本
    sizes.append(translated_size if translated_size else original_size)


# 获取色卡名称及对应的图片链接
prop_item_wrappers = soup.find_all("div", class_="prop-item-inner-wrapper")
for prop_item_wrapper in prop_item_wrappers:
    prop_name = prop_item_wrapper.find("div", class_="prop-name")
    if prop_name:
        color_name = prop_name.get_text(strip=True)
        colors.append(color_name)

# 处理备用的色卡位置
sku_props_list = soup.find("div", class_="sku-props-list")
if sku_props_list:
    # 查找所有的色卡项
    selector_prop_items = sku_props_list.find_all("div", class_="selector-prop-item")

    for item in selector_prop_items:
        # 提取颜色名称
        color_span = item.find("span", class_="prop-item-text")
        if color_span:
            color_name = color_span.get_text(strip=True)
            colors.append(color_name)

# 添加详情图到下载列表
for idx, uri in enumerate(list_3, start=1):
    new_uri = f"\n out=C_{idx}{os.path.splitext(uri)[1]}"
    list_5.append(uri + new_uri)

list_5 = [url for url in list_5 if "lazyload.png" not in url]


def remove_duplicate_uris(uris):
    unique_uris = {}
    for item in uris:
        uri, out = item.split("\n out=")
        if uri not in unique_uris:
            unique_uris[uri] = out
    return [f"{uri}\n out={out}" for uri, out in unique_uris.items()]


list_5 = remove_duplicate_uris(list_5)

# 将获得图片链接写入下载列表
with open("down.txt", "w", encoding="utf-8") as file:
    for item in list_5:
        file.write(f"{item}\n")

# 准备下载
for item in list_5:
    url, out_info = item.split("\n out=")
    file_name = os.path.join(pic_folder, out_info.strip())
    download_links.append((url, file_name))

# 下载所有文件
download_images(download_links, pic_folder)

# 传入两个参数，一个是之前提取过的 html_content，一个是 pic_folder
baseparser(html_content, pic_folder)

# 动态构建头图列表，最多8张图片
head_images = []
for idx, uri in enumerate(list_1, start=1):
    file_name = os.path.join(pic_folder, uri)
    if os.path.exists(file_name):  # 检查文件是否已成功下载
        head_images.append(file_name)
    if len(head_images) >= 8:
        break

# 如果不足8张，用空字符串填充
while len(head_images) < 8:
    head_images.append("")

# 翻译颜色名称
translated_colors = []
for color in colors:
    translated_color = baidu_translate(color, appid, appkey)
    if translated_color:
        translated_colors.append(translated_color)
    else:
        # 如果翻译失败，保留原始名称
        translated_colors.append(color)


# 颜色选项
def spec_images(soup, pic_folder):
    """扫描 prop-item-wrapper 并下载颜色选项图片"""
    specs = []
    prop_item_wrappers = soup.find_all("div", class_="prop-item-wrapper")

    for wrapper in prop_item_wrappers:
        prop_imgs = wrapper.find_all("div", class_="prop-img")
        for index, prop_img in enumerate(prop_imgs):
            base64_data = None
            image_format = None

            if prop_img.has_attr("style"):
                style = prop_img["style"]
                # 首先尝试匹配直接的 Base64 编码
                matches = re.findall(r"url\(data:image/(.*?);base64,(.*?)\)", style)
                if matches:
                    image_format, base64_data = matches[0]
                else:
                    # 如果没有直接匹配到，则尝试匹配 CSS 变量
                    var_match = re.search(r"var\((--sf-img-\d+)\)", style)
                    if var_match:
                        var_name = var_match.group(1)
                        # 在 <style> 标签中查找变量对应的 Base64 数据
                        style_tag = soup.find("style")
                        if style_tag:
                            restr = rf"{var_name}:\s*url\(\s*\"(data:image/[^;]+;base64,[^)]+)\"\s*\)"
                            base64_match = re.search(restr, style_tag.string)
                            if base64_match:
                                base64_data = base64_match.group(1)
                                header, encoded = base64_data.split(",", 1)
                                base64_data = encoded
                                image_format = header.split("/")[1].split(";")[0]

            if base64_data and image_format:
                filename = f"spec_{len(specs) + 1}"
                file_path = download_base64_image(base64_data, image_format, pic_folder, filename)
                if file_path:
                    specs.append(file_path)

    return specs


specs = spec_images(soup, pic_folder)

# 构建色卡名称到is_spec_image图片的映射字典
n = min(len(colors), len(specs))
color_to_spec_image_dict = dict(zip(translated_colors[-n:], specs[-n:]))

# 传入两个参数，一个是之前提取过的 html_content，一个是 pic_folder
html_content = baseparser(html_content, pic_folder)

# 构建attr列表
attr = []

# 处理 size 属性
if sizes:  # 检查 sizes 是否非空
    size_values = [{"v": size} for size in sizes]
    if size_values:
        attr.append({"name": "size", "value": size_values})

# 处理 color 属性
if color_to_spec_image_dict:  # 检查 color_to_spec_image_dict 是否非空
    color_values = [{"v": color, "img": color_to_spec_image_dict[color]} for color in color_to_spec_image_dict.keys()]
    if color_values:
        attr.append({"name": "color", "value": color_values})

# 构建最终的JSON对象
updated_product_info = {
    "price": product_price,
    "itm_name": product_title,
    "img1": head_images[1],
    "img2": head_images[2],
    "img3": head_images[3],
    "img4": head_images[4],
    "img5": head_images[5],
    "img6": head_images[6],
    "img7": head_images[7],
    "img8": head_images[1],
    "itm_dsc": content_detail_html,
    "cat_id": "2",  # 根据实际情况填写
    "s_id": "2",  # 根据实际情况填写
    "attr": attr,
}

# 保存JSON文件
json_file_path = os.path.join(current_directory, "product_info.json")
with open(json_file_path, "w", encoding="utf-8") as json_file:
    json.dump(updated_product_info, json_file, ensure_ascii=False, indent=4)

print(f"Updated product information has been saved to {json_file_path}")

# 打印爬取的信息
print(f"Product Title: {product_title}")
print(f"Product Price: {product_price}")  # 打印前100个字符作为示例
print(f"Sizes: {sizes}")
print(f"Colors: {colors}")

# 打印生成的字典
print("Color to Specification Image Dictionary:")
for color, spec_image in color_to_spec_image_dict.items():
    print(f"'{color}': '{spec_image}'")

soup.find()
