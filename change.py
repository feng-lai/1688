import os
import json
import requests
from bs4 import BeautifulSoup, Tag
import re
from urllib.parse import urlsplit, unquote

# 配置
upload_url = 'https://img.maiiepay.com/globalmai/upload'
headers = {}  # 不需要设置Content-Type，因为我们将使用multipart/form-data

# 函数用于上传单个图片并获取返回的链接（用于处理 attr、img{i} 和 itm_src 字段）
def upload_image(file_path):
    try:
        with open(file_path, 'rb') as file:
            files = {'file': file}
            response = requests.post(upload_url, files=files, headers=headers)
            if response.status_code == 200:
                response_data = response.json()
                if response_data.get('code') == 0 and 'data' in response_data:
                    src = response_data['data']['src']
                    img = response_data['data']['img']
                    parsed_url = urlsplit(unquote(src))
                    file_name = os.path.basename(parsed_url.path)  # 获取路径的最后一部分，即文件名
                    
                    return file_name, img  # 返回文件名和完整URL
            print(f"Failed to upload {file_path}. Response: {response.text}")
    except Exception as e:
        print(f"Error uploading {file_path}: {e}")
    return None, None

# 新增函数：直接从接口获取图片的远程URL（用于处理 itm_dsc 字段）
def get_remote_image_url(file_path):
    try:
        with open(file_path, 'rb') as file:
            files = {'file': file}
            response = requests.post(upload_url, files=files, headers=headers)
            if response.status_code == 200:
                response_data = response.json()
                if response_data.get('code') == 0 and 'data' in response_data:
                    return response_data['data']['src'], response_data['data']['img']
            print(f"Failed to upload {file_path}. Response: {response.text}")
    except Exception as e:
        print(f"Error uploading {file_path}: {e}")
    return None, None

# 处理 itm_dsc 中的 HTML 内容，直接使用从接口获取的完整URL
def process_itm_dsc(itm_dsc_html, current_directory):
    if not itm_dsc_html:
        return itm_dsc_html

    soup = BeautifulSoup(itm_dsc_html, features='lxml')

    # 处理 <img> 标签中的图片链接
    for img_tag in soup.find_all('img'):
        for attr in ['src', 'data-lazyload-src']:
            if img_tag.has_attr(attr):
                old_path = img_tag[attr]
                if not old_path.startswith(('http://', 'https://')):
                    old_path = os.path.join(current_directory, old_path)
                    if os.path.exists(old_path):
                        new_src, _ = get_remote_image_url(old_path)  # 使用新的函数获取远程URL
                        if new_src:  # 使用完整的URL
                            img_tag[attr] = new_src
                            print(f"Updated img tag {attr}: {old_path} to {new_src}")  # 调试信息

    # 处理 CSS background 属性中的图片链接
    css_pattern = re.compile(r'url$(["\']?)(.*?)\1$', re.IGNORECASE)
    def replace_background_urls(match):
        quote_char = match.group(1)  # 匹配到的引号字符（如果有）
        url = match.group(2).strip()  # 去除首尾空格
        
        # 如果 URL 是另一个 url() 函数，则递归解析
        nested_match = re.match(r'url$(["\']?)(.*?)\1$', url, re.IGNORECASE)
        if nested_match:
            quote_char_nested = nested_match.group(1)
            url = nested_match.group(2).strip()

        if not url.startswith(('http://', 'https://')):
            old_path = os.path.join(current_directory, url)
            if os.path.exists(old_path):
                new_src, _ = get_remote_image_url(old_path)  # 使用新的函数获取远程URL
                if new_src:  # 使用完整的URL
                    return f"url({quote_char}{new_src}{quote_char})"
        return match.group(0)

    # 查找并替换所有 style 属性中的 background 图片链接
    for style_attr in soup.find_all(style=True):
        style_value = style_attr['style']
        new_style_value = css_pattern.sub(replace_background_urls, style_value)
        if new_style_value != style_value:
            style_attr['style'] = new_style_value

    # 查找并替换所有 <style> 标签中的 background 图片链接
    for style_tag in soup.find_all('style'):
        style_content = style_tag.string
        if style_content:
            new_style_content = css_pattern.sub(replace_background_urls, style_content)
            if new_style_content != style_content:
                style_tag.string = new_style_content

    return str(soup)

# 处理 attr 字段，使用经过处理的文件名
def process_attr(attr, current_directory):
    if not attr or not isinstance(attr, list):
        return attr

    for item in attr:
        if item.get('name') == 'color':
            for color_item in item.get('value', []):
                if 'img' in color_item and color_item['img']:
                    # 专门为颜色选项图片设置的逻辑：进入pic文件夹查找图片
                    pic_folder = os.path.join(current_directory, 'pic')
                    old_path = os.path.join(pic_folder, color_item['img'])
                    if os.path.exists(old_path):
                        new_src, _ = upload_image(old_path)
                        if new_src:
                            color_item['img'] = new_src  # 只保留文件名
                            print(f"Updated color image: {old_path} to {new_src}")  # 调试信息

    return attr

# 处理 img{i} 字段，使用经过处理的文件名
def process_img_fields(product_info, current_directory):
    for key in [f'img{i}' for i in range(1, 9)]:
        old_path = product_info.get(key)
        if old_path and os.path.exists(old_path):
            new_src, _ = upload_image(old_path)
            if new_src:
                product_info[key] = new_src  # 只保留文件名

    return product_info

# 处理 itm_src 字段，使用完整的远程URL
def process_itm_src(itm_src_list, current_directory):
    if not itm_src_list:
        return itm_src_list

    for i, item in enumerate(itm_src_list):
        if isinstance(item, dict) and 'src' in item:
            old_path = item['src']
            if not old_path.startswith(('http://', 'https://')):
                old_path = os.path.join(current_directory, old_path)
                if os.path.exists(old_path):
                    _, new_img = upload_image(old_path)
                    if new_img:  # 使用完整的URL
                        itm_src_list[i]['src'] = new_img
                        print(f"Updated itm_src image: {old_path} to {new_img}")  # 调试信息

    return itm_src_list

# 保存更新后的JSON文件到指定名称
def save_updated_json(updated_data, output_file_name='updated_product_info.json'):
    output_path = os.path.join(os.getcwd(), output_file_name)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as json_file:
        json.dump(updated_data, json_file, ensure_ascii=False, indent=4)

    print(f"Updated product information has been saved to {output_path}")

# 主函数
def main():
    current_directory = os.getcwd()
    pic_folder = os.path.join(current_directory, 'pic')
    json_file_path = os.path.join(current_directory, 'product_info.json')

    # 确保图片保存目录已创建
    os.makedirs(pic_folder, exist_ok=True)

    # 加载原始 JSON 文件
    with open(json_file_path, 'r', encoding='utf-8') as json_file:
        product_info = json.load(json_file)

    # 更新 itm_dsc 字段
    product_info['itm_dsc'] = process_itm_dsc(product_info.get('itm_dsc', ''), current_directory)

    # 更新 attr 字段
    product_info['attr'] = process_attr(product_info.get('attr', []), current_directory)

    # 更新 img{i} 字段
    product_info = process_img_fields(product_info, current_directory)

    # 更新 itm_src 字段
    product_info['itm_src'] = process_itm_src(product_info.get('itm_src', []), current_directory)

    # 保存更新后的 JSON 文件
    save_updated_json(product_info)

    print("Process completed. The JSON file with remote image links has been updated.")

if __name__ == "__main__":
    main()