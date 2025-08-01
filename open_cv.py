# -*- coding: utf-8 -*-
"""
Created on Tue Jan 21 11:23:03 2025

@author: LEE
"""

import cv2
import numpy as np

img = cv2.imread("pic/O1CN01TLMaq61QRgO7FxndU_!!2206871851973-0-cib.jpg") # 替换为你的图片地址
alpha = 2.0 # 调整这个值来增加亮度
beta = -160 # 调整这个值来增加对比度
new = cv2.convertScaleAbs(img, alpha=alpha, beta=beta) # 转换并调整亮度对比度
new = np.clip(new, 0, 255).astype(np.uint8) # 限制像素值在0-255之间并转换为8位无符号整数
cv2.imwrite("cleaned.png", new) # 保存处理后的图像