import os
import base64
import re


def baseparser(html_content, pic_folder):
#url(data:image/jpeg;base64,
    image_matches = re.findall(r'url\("data:image/(.*?);base64,(.*?)"\)', html_content)
    image_matches_2 = re.findall(r'url\(data:image/(.*?);base64,(.*?)\)', html_content)
    image_matches = image_matches + image_matches_2
    for index, (image_format, base64_data) in enumerate(image_matches):
        image_data = base64.urlsafe_b64decode(base64_data)
        file_name = pic_folder + f"/baseimage_{index + 1}.{image_format}"
        with open(file_name, "wb") as image_file:
            image_file.write(image_data)

        print(f"Saved baseimage {file_name}")


current_directory = os.getcwd()
html_file_name = "2024_12_9 12：29：14.html"
file_path = os.path.join(current_directory, html_file_name)

with open(file_path, "r", encoding="utf-8") as file:
    html_content = file.read()

pic_folder = "pic"
os.makedirs(pic_folder, exist_ok=True)

# 传入两个参数，一个是之前提取过的 html_content，一个是 pic_folder
baseparser(html_content, pic_folder)
