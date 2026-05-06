"""
TourGPT - 智能旅游路线规划系统
基于 Flask + DeepSeek API + RAG + 高德地图API
"""

# type: ignore
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS  # type: ignore
import requests
from datetime import datetime
import uuid
import re
from typing import Any, Dict, List, Optional

app = Flask(__name__)
app.secret_key = 'tour-gpt-secret-key-2024'
CORS(app)

# DeepSeek API 配置
DEEPSEEK_API_KEY = 'sk-268a82f805fb43c680d69e04672aa7e4'
DEEPSEEK_API_URL = 'https://api.deepseek.com/v1/chat/completions'

# 高德地图 API 配置 (WebService API)
GAODE_MAP_KEY = '96c4ea4b833fef5c249b84a8a06b389e'

# 景点数据库 (RAG 知识库) - 真实数据
ATTRACTIONS_DB = [
    {
        "id": "1", "name": "故宫博物院", "city": "北京", "type": "文化",
        "rating": 4.8, "price": 60, "duration": 4,
        "description": "世界上现存规模最大、保存最为完整的木质结构古建筑之一",
        "image": "https://img.aitime.com/uploadfile/2023/1116/20231116092034397.jpg",
        "tags": ["世界遗产", "历史文化", "必游"],
        "lat": 39.917834, "lng": 116.397026
    },
    {
        "id": "2", "name": "八达岭长城", "city": "北京", "type": "文化",
        "rating": 4.7, "price": 45, "duration": 5,
        "description": "中国古代伟大的防御工程，万里长城巍峨壮观",
        "image": "https://img.aitime.com/uploadfile/2024/0315/20240315101746677.jpg",
        "tags": ["世界遗产", "户外", "必游"],
        "lat": 40.431912, "lng": 116.570375
    },
    {
        "id": "3", "name": "西湖", "city": "杭州", "type": "自然",
        "rating": 4.9, "price": 0, "duration": 6,
        "description": "人间天堂，苏轼笔下'淡妆浓抹总相宜'的绝美湖光",
        "image": "https://img.aitime.com/uploadfile/2024/0429/20240429102457189.jpg",
        "tags": ["世界遗产", "自然风光", "必游"],
        "lat": 30.246349, "lng": 120.148243
    },
    {
        "id": "4", "name": "外滩", "city": "上海", "type": "城市",
        "rating": 4.6, "price": 0, "duration": 3,
        "description": "上海最著名的景观，黄浦江畔万国建筑博览群",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919093057599.jpg",
        "tags": ["夜景", "城市观光"],
        "lat": 31.240500, "lng": 121.490075
    },
    {
        "id": "5", "name": "鼓浪屿", "city": "厦门", "type": "度假",
        "rating": 4.7, "price": 0, "duration": 5,
        "description": "海上花园，万国建筑博览，文艺青年的打卡圣地",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919101934571.jpg",
        "tags": ["海岛", "文艺", "休闲"],
        "lat": 24.446744, "lng": 118.062561
    },
    {
        "id": "6", "name": "九寨沟", "city": "阿坝", "type": "自然",
        "rating": 4.9, "price": 169, "duration": 8,
        "description": "人间仙境，色彩斑斓的高原湖泊群",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "自然风光", "摄影"],
        "lat": 33.102578, "lng": 103.912651
    },
    {
        "id": "7", "name": "丽江古城", "city": "丽江", "type": "文化",
        "rating": 4.6, "price": 0, "duration": 6,
        "description": "世界文化遗产，古朴的纳西族古镇",
        "image": "https://img.aitime.com/uploadfile/2023/0908/20230908094852393.jpg",
        "tags": ["世界遗产", "古镇", "民俗"],
        "lat": 26.872108, "lng": 100.232265
    },
    {
        "id": "8", "name": "张家界国家森林公园", "city": "张家界", "type": "自然",
        "rating": 4.8, "price": 225, "duration": 7,
        "description": "世界地质公园，《阿凡达》取景地",
        "image": "https://img.aitime.com/uploadfile/2023/0907/20230907102436166.jpg",
        "tags": ["世界遗产", "奇峰怪石", "徒步"],
        "lat": 29.117300, "lng": 110.446325
    },
    {
        "id": "9", "name": "天坛", "city": "北京", "type": "文化",
        "rating": 4.7, "price": 34, "duration": 3,
        "description": "明清皇帝祭天祈谷的圣地",
        "image": "https://img.aitime.com/uploadfile/2023/0825/20230825095527816.jpg",
        "tags": ["世界遗产", "历史文化"],
        "lat": 39.882856, "lng": 116.410580
    },
    {
        "id": "10", "name": "颐和园", "city": "北京", "type": "文化",
        "rating": 4.8, "price": 30, "duration": 4,
        "description": "中国现存规模最大的皇家园林",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918103726152.jpg",
        "tags": ["世界遗产", "园林", "休闲"],
        "lat": 39.999459, "lng": 116.274229
    },
    {
        "id": "11", "name": "乌镇", "city": "嘉兴", "type": "文化",
        "rating": 4.6, "price": 0, "duration": 5,
        "description": "江南水乡的典型代表，小桥流水人家",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918095755127.jpg",
        "tags": ["古镇", "水乡", "民俗"],
        "lat": 30.744442, "lng": 120.486712
    },
    {
        "id": "12", "name": "宽窄巷子", "city": "成都", "type": "文化",
        "rating": 4.5, "price": 0, "duration": 3,
        "description": "成都最具代表性的历史文化街区",
        "image": "https://img.aitime.com/uploadfile/2023/0828/20230828095152819.jpg",
        "tags": ["美食", "文化", "休闲"],
        "lat": 30.659843, "lng": 104.055815
    },
    # === 新增景点（来自 Wikipedia 数据源）===
    {
        "id": "13", "name": "天安门广场", "city": "北京", "type": "城市",
        "rating": 4.6, "price": 0, "duration": 2,
        "description": "世界上最大的城市广场之一，位于北京市中心",
        "image": "https://img.aitime.com/uploadfile/2023/0825/20230825095527816.jpg",
        "tags": ["地标", "历史文化", "免费"],
        "lat": 39.905056, "lng": 116.397540
    },
    {
        "id": "14", "name": "圆明园", "city": "北京", "type": "文化",
        "rating": 4.7, "price": 10, "duration": 3,
        "description": "清代皇家园林，1860年被英法联军焚毁",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918103726152.jpg",
        "tags": ["世界遗产", "历史", "园林"],
        "lat": 40.007244, "lng": 116.305099
    },
    {
        "id": "15", "name": "南锣鼓巷", "city": "北京", "type": "文化",
        "rating": 4.5, "price": 0, "duration": 2,
        "description": "北京最古老的街区之一，保留完好的胡同文化",
        "image": "https://img.aitime.com/uploadfile/2023/0825/20230825095527816.jpg",
        "tags": ["胡同", "美食", "文创"],
        "lat": 39.935261, "lng": 116.405815
    },
    {
        "id": "16", "name": "东方明珠塔", "city": "上海", "type": "地标",
        "rating": 4.6, "price": 220, "duration": 2,
        "description": "上海的标志性建筑，塔高468米",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919093057599.jpg",
        "tags": ["夜景", "地标", "观光"],
        "lat": 31.239708, "lng": 121.499780
    },
    {
        "id": "17", "name": "豫园", "city": "上海", "type": "文化",
        "rating": 4.6, "price": 40, "duration": 2,
        "description": "明代私家园林，江南古典园林的代表",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919093057599.jpg",
        "tags": ["园林", "历史文化", "美食"],
        "lat": 31.227428, "lng": 121.489975
    },
    {
        "id": "18", "name": "灵隐寺", "city": "杭州", "type": "文化",
        "rating": 4.7, "price": 75, "duration": 3,
        "description": "杭州最著名的佛教寺院，始建于东晋",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919093057599.jpg",
        "tags": ["佛教", "历史文化", "祈福"],
        "lat": 30.237075, "lng": 120.062683
    },
    {
        "id": "19", "name": "千岛湖", "city": "杭州", "type": "自然",
        "rating": 4.7, "price": 130, "duration": 6,
        "description": "人工湖，拥有1078个岛屿，风景秀丽",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919093057599.jpg",
        "tags": ["湖泊", "自然风光", "度假"],
        "lat": 29.883333, "lng": 119.033333
    },
    {
        "id": "20", "name": "黄山", "city": "黄山", "type": "自然",
        "rating": 4.9, "price": 230, "duration": 8,
        "description": "中国著名的山脉，以奇松、怪石、云海、温泉著称",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "自然奇观", "登山"],
        "lat": 30.128611, "lng": 118.158333
    },
    {
        "id": "21", "name": "宏村", "city": "黄山", "type": "文化",
        "rating": 4.8, "price": 104, "duration": 4,
        "description": "皖南古村落的代表，被誉为'画里乡村'",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "古镇", "摄影"],
        "lat": 29.909722, "lng": 117.981389
    },
    {
        "id": "22", "name": "布达拉宫", "city": "拉萨", "type": "文化",
        "rating": 4.9, "price": 200, "duration": 4,
        "description": "世界上海拔最高的宫殿，藏传佛教圣地",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "宗教", "地标"],
        "lat": 29.657977, "lng": 91.117431
    },
    {
        "id": "23", "name": "大昭寺", "city": "拉萨", "type": "文化",
        "rating": 4.8, "price": 85, "duration": 3,
        "description": "藏王松赞干布建造的寺庙，藏传佛教圣地",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "佛教", "文化"],
        "lat": 29.653333, "lng": 91.123056
    },
    {
        "id": "24", "name": "漓江", "city": "桂林", "type": "自然",
        "rating": 4.9, "price": 210, "duration": 6,
        "description": "桂林山水的精华，乘船可欣赏两岸喀斯特地貌",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "山水", "漂流"],
        "lat": 25.016667, "lng": 110.283333
    },
    {
        "id": "25", "name": "阳朔西街", "city": "桂林", "type": "文化",
        "rating": 4.6, "price": 0, "duration": 3,
        "description": "阳朔最热闹的商业街，充满异国情调",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["夜生活", "美食", "洋人街"],
        "lat": 24.778611, "lng": 110.496667
    },
    {
        "id": "26", "name": "苏州园林", "city": "苏州", "type": "文化",
        "rating": 4.8, "price": 70, "duration": 4,
        "description": "苏州古典园林的代表，展现江南园林艺术精华",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918095755127.jpg",
        "tags": ["世界遗产", "园林", "文化"],
        "lat": 31.325278, "lng": 120.621389
    },
    {
        "id": "27", "name": "平遥古城", "city": "晋中", "type": "文化",
        "rating": 4.7, "price": 125, "duration": 5,
        "description": "保存最完整的明清古城之一",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918095755127.jpg",
        "tags": ["世界遗产", "古城", "文化"],
        "lat": 37.201389, "lng": 112.152778
    },
    {
        "id": "28", "name": "兵马俑", "city": "西安", "type": "文化",
        "rating": 4.9, "price": 120, "duration": 4,
        "description": "秦始皇陵的陪葬坑，世界第八大奇迹",
        "image": "https://img.aitime.com/uploadfile/2023/0825/20230825095527816.jpg",
        "tags": ["世界遗产", "历史", "博物馆"],
        "lat": 34.384722, "lng": 109.278611
    },
    {
        "id": "29", "name": "大唐不夜城", "city": "西安", "type": "城市",
        "rating": 4.7, "price": 0, "duration": 3,
        "description": "以盛唐文化为主题的步行街，夜景璀璨",
        "image": "https://img.aitime.com/uploadfile/2023/0825/20230825095527816.jpg",
        "tags": ["夜景", "文化", "美食"],
        "lat": 34.221389, "lng": 108.946111
    },
    {
        "id": "30", "name": "长江三峡", "city": "重庆", "type": "自然",
        "rating": 4.8, "price": 0, "duration": 8,
        "description": "瞿塘峡、巫峡、西陵峡的总称，风景壮丽",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "江河", "邮轮"],
        "lat": 30.829444, "lng": 110.678056
    },
    {
        "id": "31", "name": "洪崖洞", "city": "重庆", "type": "城市",
        "rating": 4.7, "price": 0, "duration": 2,
        "description": "重庆最具代表性的夜景打卡地，吊脚楼建筑群",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["夜景", "地标", "美食"],
        "lat": 29.562778, "lng": 106.587500
    },
    {
        "id": "32", "name": "蜈支洲岛", "city": "三亚", "type": "度假",
        "rating": 4.8, "price": 144, "duration": 6,
        "description": "三亚最热门海岛，潜水胜地",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919101934571.jpg",
        "tags": ["海岛", "潜水", "度假"],
        "lat": 18.307861, "lng": 109.765083
    },
    {
        "id": "33", "name": "亚龙湾", "city": "三亚", "type": "度假",
        "rating": 4.7, "price": 0, "duration": 4,
        "description": "天下第一湾，海水清澈，沙滩细腻",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919101934571.jpg",
        "tags": ["海滩", "度假", "潜水"],
        "lat": 18.169722, "lng": 109.641389
    },
    {
        "id": "34", "name": "凤凰古城", "city": "湘西", "type": "文化",
        "rating": 4.6, "price": 0, "duration": 4,
        "description": "沈从文故乡，沱江两岸的吊脚楼群",
        "image": "https://img.aitime.com/uploadfile/2023/0908/20230908094852393.jpg",
        "tags": ["古镇", "文学", "夜景"],
        "lat": 27.948056, "lng": 109.596389
    },
    {
        "id": "35", "name": "峨眉山", "city": "乐山", "type": "自然",
        "rating": 4.8, "price": 160, "duration": 6,
        "description": "中国佛教四大名山之一，金顶日出壮观",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["世界遗产", "佛教", "登山"],
        "lat": 29.525278, "lng": 103.336944
    },
    {
        "id": "36", "name": "青岛栈桥", "city": "青岛", "type": "城市",
        "rating": 4.6, "price": 0, "duration": 2,
        "description": "青岛标志性景点，百年历史",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919101934571.jpg",
        "tags": ["地标", "海滨", "免费"],
        "lat": 36.067083, "lng": 120.302889
    },
    {
        "id": "37", "name": "趵突泉", "city": "济南", "type": "自然",
        "rating": 4.7, "price": 40, "duration": 2,
        "description": "济南七十二名泉之首，被誉为'天下第一泉'",
        "image": "https://img.aitime.com/uploadfile/2023/0918/20230918095755127.jpg",
        "tags": ["泉水", "园林", "文化"],
        "lat": 36.666111, "lng": 117.010278
    },
    {
        "id": "38", "name": "雪乡", "city": "牡丹江", "type": "自然",
        "rating": 4.8, "price": 120, "duration": 4,
        "description": "中国雪景最美的地方，童话般的雪蘑菇",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["冰雪", "摄影", "冬季"],
        "lat": 44.337778, "lng": 128.563056
    },
    {
        "id": "39", "name": "长白山", "city": "延边", "type": "自然",
        "rating": 4.8, "price": 125, "duration": 6,
        "description": "东北最高峰，天池神秘莫测",
        "image": "https://img.aitime.com/uploadfile/2023/0914/20230914095233136.jpg",
        "tags": ["天池", "滑雪", "温泉"],
        "lat": 41.991111, "lng": 128.069722
    },
    {
        "id": "40", "name": "洱海", "city": "大理", "type": "自然",
        "rating": 4.8, "price": 0, "duration": 5,
        "description": "云南第二大淡水湖，风光秀丽",
        "image": "https://img.aitime.com/uploadfile/2023/0919/20230919101934571.jpg",
        "tags": ["湖泊", "骑行", "文艺"],
        "lat": 25.769444, "lng": 100.236667
    }
]


# 系统提示词
SYSTEM_PROMPT = """你是 TourGPT，一个专业的智能旅游路线规划助手。

景点知识库（RAG）：
""" + "\n".join([
    f"- {a['name']}（{a['city']}）：评分{a['rating']}，门票{'¥' + str(a['price']) if a['price'] > 0 else '免费'}，建议游览{a['duration']}小时"  # pyright: ignore[reportOperatorIssue]
    for a in ATTRACTIONS_DB
]) + """

你可以帮助用户：
1. 推荐热门旅游景点和目的地
2. 根据用户需求（目的地、天数、预算、偏好）规划完整旅游路线
3. 提供景点门票、交通、住宿、餐饮等预算信息
4. 回答各种旅游相关问题

当用户确认要保存路线时，请回复格式：[SAVE_ROUTE] 路线名称 | 目的地 | 天数"""

# 火车站和机场数据库
STATIONS_DB = {
    "北京": {
        "火车站": [
            {"name": "北京站", "lat": 39.9046, "lng": 116.4279},
            {"name": "北京西站", "lat": 39.8949, "lng": 116.3163},
            {"name": "北京南站", "lat": 39.8653, "lng": 116.3786},
            {"name": "北京北站", "lat": 39.9428, "lng": 116.3551},
            {"name": "北京朝阳站", "lat": 39.9214, "lng": 116.4433}
        ],
        "机场": [
            {"name": "首都国际机场T3", "lat": 40.0498, "lng": 116.6030},
            {"name": "大兴国际机场", "lat": 39.5096, "lng": 116.4105}
        ]
    },
    "上海": {
        "火车站": [
            {"name": "上海站", "lat": 31.2511, "lng": 121.4510},
            {"name": "上海虹桥站", "lat": 31.1948, "lng": 121.3208},
            {"name": "上海南站", "lat": 31.1531, "lng": 121.4355}
        ],
        "机场": [
            {"name": "浦东国际机场", "lat": 31.1443, "lng": 121.8054},
            {"name": "虹桥国际机场", "lat": 31.1982, "lng": 121.3264}
        ]
    },
    "杭州": {
        "火车站": [
            {"name": "杭州站", "lat": 30.2518, "lng": 120.1770},
            {"name": "杭州东站", "lat": 30.2912, "lng": 120.2142}
        ],
        "机场": [
            {"name": "萧山国际机场", "lat": 30.2294, "lng": 120.4344}
        ]
    },
    "成都": {
        "火车站": [
            {"name": "成都站", "lat": 30.6985, "lng": 104.0633},
            {"name": "成都东站", "lat": 30.6269, "lng": 104.1455},
            {"name": "成都南站", "lat": 30.5981, "lng": 104.0719}
        ],
        "机场": [
            {"name": "双流国际机场", "lat": 30.5784, "lng": 103.9470},
            {"name": "天府国际机场", "lat": 30.3114, "lng": 104.4436}
        ]
    },
    "厦门": {
        "火车站": [
            {"name": "厦门站", "lat": 24.4796, "lng": 118.1082},
            {"name": "厦门北站", "lat": 24.6107, "lng": 118.0535}
        ],
        "机场": [
            {"name": "高崎国际机场", "lat": 24.5441, "lng": 118.1268}
        ]
    },
    "阿坝": {
        "火车站": [],
        "机场": [
            {"name": "九寨沟黄龙机场", "lat": 32.7399, "lng": 103.6791}
        ]
    },
    "丽江": {
        "火车站": [
            {"name": "丽江站", "lat": 26.8708, "lng": 100.2377}
        ],
        "机场": [
            {"name": "三义机场", "lat": 26.6782, "lng": 100.2458}
        ]
    },
    "张家界": {
        "火车站": [
            {"name": "张家界站", "lat": 29.1161, "lng": 110.4768}
        ],
        "机场": [
            {"name": "荷花国际机场", "lat": 29.1029, "lng": 110.4469}
        ]
    }
}

# 存储用户路线
user_routes = []


def call_deepseek(messages):
    """调用 DeepSeek API"""
    try:
        response = requests.post(
            DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": messages,
                "max_tokens": 2000,
                "temperature": 0.7
            },
            timeout=30
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"抱歉，服务暂时不可用：{str(e)}"


@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat() -> Any:
    """AI 对话接口"""
    data: Dict[str, Any] = request.get_json() or {}
    user_message: str = data.get('message', '')
    
    messages: List[Dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]
    
    response: str = call_deepseek(messages)
    return jsonify({"response": response})


@app.route('/api/plan-route', methods=['POST'])
def plan_route() -> Any:
    """智能路线规划接口"""
    data: Dict[str, Any] = request.get_json() or {}
    destination: str = data.get('destination', '')
    days: int = data.get('days', 3)
    budget: int = data.get('budget', 3000)
    preferences: List[str] = data.get('preferences', [])
    
    # 获取目的地景点
    city_attractions = [a for a in ATTRACTIONS_DB if a['city'] == destination]
    if not city_attractions:
        city_attractions = ATTRACTIONS_DB[:4]
    
    # 构建规划提示词
    plan_prompt = f"""请为去{destination}旅游{days}天，预算{budget}元，规划一份详细的行程安排。

景点列表：
""" + "\n".join([
        f"- {a['name']}：{'¥' + str(a['price']) if a['price'] > 0 else '免费'}，需{a['duration']}小时"
        for a in city_attractions
    ]) + """

请按以下JSON格式返回（只需返回JSON，不要其他内容）：
{
    "name": "路线名称",
    "destination": "目的地",
    "days": 天数,
    "budget": {
        "transport": 交通费,
        "accommodation": 住宿费,
        "food": 餐饮费,
        "tickets": 门票费,
        "total": 总费用
    },
    "itinerary": [
        {
            "day": 1,
            "date": "第1天",
            "items": [
                {"time": "上午", "attraction": "景点名", "duration": "2小时", "tip": "小贴士"}
            ]
        }
    ]
}"""
    
    messages = [
        {"role": "system", "content": "你是一个旅游规划专家，请只返回JSON格式的数据。"},
        {"role": "user", "content": plan_prompt}
    ]
    
    response = call_deepseek(messages)
    
    # 尝试解析JSON
    import re
    json_match = re.search(r'\{[\s\S]*\}', response)
    if json_match:
        try:
            route_data = eval(json_match.group())
            # 添加景点坐标信息
            for day in route_data.get('itinerary', []):
                for item in day.get('items', []):
                    att_name = item.get('attraction', '')
                    for att in city_attractions:
                        if att['name'] in att_name or att_name in att['name']:
                            item['lat'] = att.get('lat')
                            item['lng'] = att.get('lng')
                            break
            return jsonify({"success": True, "route": route_data})
        except:
            pass
    
    # 如果解析失败，返回错误信息
    return jsonify({
        "success": False,
        "error": "路线规划生成失败，请稍后重试或尝试调整您的需求"
    }), 500


@app.route('/api/destinations', methods=['GET'])
def get_destinations() -> Any:
    """获取目的地列表"""
    return jsonify(ATTRACTIONS_DB)


@app.route('/api/destination/<city>', methods=['GET'])
def get_destination(city: str) -> Any:
    """获取特定城市的景点"""
    city_attractions: List[Dict[str, Any]] = [a for a in ATTRACTIONS_DB if a['city'] == city]
    return jsonify(city_attractions if city_attractions else [])


@app.route('/api/routes', methods=['GET'])
def get_routes() -> Any:
    """获取用户路线"""
    return jsonify(user_routes)


@app.route('/api/route', methods=['POST'])
def save_route() -> Any:
    """保存路线"""
    data: Dict[str, Any] = request.get_json() or {}
    route: Dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "name": data.get('name', '未命名路线'),
        "destination": data.get('destination', ''),
        "days": data.get('days', 1),
        "budget": data.get('budget', {}),
        "itinerary": data.get('itinerary', []),
        "created_at": datetime.now().isoformat()
    }
    user_routes.append(route)
    return jsonify({"success": True, "route": route})


@app.route('/api/route/<route_id>', methods=['DELETE'])
def delete_route(route_id: str) -> Any:
    """删除路线"""
    global user_routes
    user_routes = [r for r in user_routes if r['id'] != route_id]
    return jsonify({"success": True})


@app.route('/api/route/<route_id>', methods=['GET'])
def get_route(route_id: str) -> Any:
    """获取单条路线"""
    route = next((r for r in user_routes if r['id'] == route_id), None)
    if route:
        return jsonify(route)
    return jsonify({"error": "路线不存在"}), 404


@app.route('/api/transit', methods=['GET'])
def get_transit_route() -> Any:
    """公交路线规划接口"""
    from_lat = request.args.get('from_lat', type=float)
    from_lng = request.args.get('from_lng', type=float)
    to_lat = request.args.get('to_lat', type=float)
    to_lng = request.args.get('to_lng', type=float)
    
    if not all([from_lat, from_lng, to_lat, to_lng]):
        return jsonify({"error": "缺少坐标参数"}), 400
    
    # 调用高德地图公交路线API
    try:
        url = "https://restapi.amap.com/v3/direction/transit/integrated"
        params: Dict[str, str] = {
            "key": GAODE_MAP_KEY,
            "origin": f"{from_lng},{from_lat}",  # 高德API格式：lng,lat
            "destination": f"{to_lng},{to_lat}",
            "city": "全国",
            "cityd": "全国",
            "extensions": "all"
        }
        
        response = requests.get(url, params=params, timeout=10)
        data: Dict[str, Any] = response.json()
        
        if data.get('status') == '1':
            transits: List[Dict[str, Any]] = data.get('route', {}).get('transits', [])
            parsed_routes: List[Dict[str, Any]] = []
            
            for idx, transit in enumerate(transits[:3]):
                # 解析线路名称
                line_names: List[str] = []
                segments: List[Dict[str, Any]] = transit.get('segments', [])
                for seg in segments:
                    buslines: List[Dict[str, Any]] = seg.get('bus', {}).get('buslines', [])
                    for line in buslines:
                        name: str = line.get('name', '')
                        if name:
                            name = name.split('(')[0].strip()
                        if name and name not in line_names:
                            line_names.append(name)
                
                # 生成标题
                title: str
                if line_names:
                    if len(line_names) == 1:
                        title = line_names[0]
                    else:
                        title = " → ".join(line_names[:2]) + (f" 等{len(line_names)}条线" if len(line_names) > 2 else "")
                else:
                    title = f"公交方案 {idx + 1}"
                
                parsed_routes.append({
                    "title": title,
                    "duration": int(transit.get('duration', 0)) // 60,  # 转换为分钟
                    "distance": int(transit.get('distance', 0)),  # 米
                    "cost": float(transit.get('cost', 0)) or 2,  # 费用
                    "segments": []  # 详细分段
                })
            
            return jsonify({
                "success": True,
                "routes": parsed_routes
            })
        else:
            return jsonify({
                "success": False,
                "error": "公交路线查询失败：" + data.get('info', '请检查坐标是否正确')
            }), 400
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"服务暂时不可用：{str(e)}"
        }), 503


@app.route('/api/to-attraction', methods=['GET'])
def get_to_attraction_route() -> Any:
    """获取火车站/机场到景点的路线"""
    city: str = request.args.get('city', '') or ''
    destination: str = request.args.get('destination', '') or ''  # 景点名称
    dest_lat = request.args.get('dest_lat', type=float)
    dest_lng = request.args.get('dest_lng', type=float)
    
    if not dest_lat or not dest_lng:
        return jsonify({"error": "缺少目的地坐标"}), 400
    
    # 获取城市的火车站和机场
    stations: Dict[str, Any] = STATIONS_DB.get(city, {})
    train_stations: List[Dict[str, Any]] = stations.get("火车站", [])
    airports: List[Dict[str, Any]] = stations.get("机场", [])
    
    result: Dict[str, Any] = {
        "success": True,
        "fromStations": [],
        "fromAirports": []
    }
    
    # 为每个火车站计算路线
    for station in train_stations:
        routes = get_real_transit_routes(station['lat'], station['lng'], dest_lat, dest_lng, city)
        result["fromStations"].append({
            "station": station,
            "routes": routes
        })
    
    # 为每个机场计算路线
    for airport in airports:
        routes = get_real_transit_routes(airport['lat'], airport['lng'], dest_lat, dest_lng, city)
        result["fromAirports"].append({
            "airport": airport,
            "routes": routes
        })
    
    return jsonify(result)


def get_real_transit_routes(from_lat: float, from_lng: float, to_lat: float, to_lng: float, city: str) -> List[Dict[str, Any]]:
    """调用高德地图公交API并解析具体线路，失败则使用驾车路线"""
    try:
        url = "https://restapi.amap.com/v3/direction/transit/integrated"
        params: Dict[str, str] = {
            "key": GAODE_MAP_KEY,
            "origin": f"{from_lng},{from_lat}",
            "destination": f"{to_lng},{to_lat}",
            "city": "全国",
            "cityd": "全国",
            "extensions": "all"
        }
        
        response = requests.get(url, params=params, timeout=10)
        data: Dict[str, Any] = response.json()
        
        if data.get('status') == '1':
            transits: List[Dict[str, Any]] = data.get('route', {}).get('transits', [])
            parsed_routes: List[Dict[str, Any]] = []
            
            for transit in transits[:3]:
                parsed_route: Dict[str, Any] = {
                    "type": "transit",
                    "title": f"公交方案 {len(parsed_routes) + 1}",
                    "duration": int(transit.get('duration', 0)) // 60,
                    "distance": int(transit.get('distance', 0)),
                    "cost": float(transit.get('cost', 0)) or 2,
                    "lines": [],
                    "segments": []
                }
                
                segments: List[Dict[str, Any]] = transit.get('segments', [])
                line_names: List[str] = []
                
                for segment in segments:
                    walking: Dict[str, Any] = segment.get('walking', {})
                    steps: List[Dict[str, Any]] = walking.get('steps', [])
                    if steps:
                        total_walk_distance: int = 0
                        for step in steps:
                            total_walk_distance += int(step.get('distance', 0))
                            parsed_route["segments"].append({
                                "mode": "walking",
                                "instruction": step.get('instruction', '步行'),
                                "distance": int(step.get('distance', 0)),
                                "duration": int(step.get('duration', 0)) // 60
                            })
                        if total_walk_distance > 0 and not walking.get('steps'):
                            parsed_route["segments"].append({
                                "mode": "walking",
                                "instruction": f"步行约{total_walk_distance}米",
                                "distance": total_walk_distance,
                                "duration": int(transit.get('walking_distance', 0)) // 60 if transit.get('walking_distance') else 0
                            })
                    
                    bus: Dict[str, Any] = segment.get('bus', {})
                    buslines: List[Dict[str, Any]] = bus.get('buslines', [])
                    if buslines:
                        for busline in buslines:
                            line_name: str = busline.get('name', '') or ''
                            line_name = line_name.replace('（', '(').replace('）', ')').split('(')[0].strip()
                            if line_name and line_name not in line_names:
                                line_names.append(line_name)
                            
                            mode: str = 'bus'
                            if '地铁' in line_name or '号线' in (busline.get('id', '') or ''):
                                mode = 'subway'
                            
                            parsed_route["segments"].append({
                                "mode": mode,
                                "instruction": f"乘坐{line_name}",
                                "distance": int(busline.get('distance', 0)),
                                "duration": int(busline.get('duration', 0)) // 60
                            })
                
                if line_names:
                    parsed_route["lines"] = line_names
                    if len(line_names) == 1:
                        parsed_route["title"] = line_names[0]
                    else:
                        parsed_route["title"] = " → ".join(line_names[:2]) + (f" 等{len(line_names)}条线" if len(line_names) > 2 else "")
                
                parsed_routes.append(parsed_route)
            
            if parsed_routes:
                return parsed_routes
    except Exception as e:
        print(f"公交API调用失败: {e}")
    
    # 公交失败，使用驾车路线作为备选
    try:
        url = "https://restapi.amap.com/v3/direction/driving"
        params: Dict[str, str] = {
            "key": GAODE_MAP_KEY,
            "origin": f"{from_lng},{from_lat}",
            "destination": f"{to_lng},{to_lat}",
            "extensions": "all"
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('status') == '1':
            paths = data.get('route', {}).get('paths', [])
            parsed_routes = []
            
            for idx, path in enumerate(paths[:2]):
                steps = path.get('steps', [])
                segments = []
                for step in steps:
                    instruction = step.get('instruction', '')
                    road_name = step.get('road_name', '')
                    distance = int(step.get('distance', 0))
                    duration = int(step.get('duration', 0)) // 60
                    
                    if road_name and road_name != '无名路':
                        segments.append({
                            "mode": "driving",
                            "instruction": f"沿{road_name}行驶",
                            "distance": distance,
                            "duration": duration
                        })
                    elif instruction:
                        segments.append({
                            "mode": "driving",
                            "instruction": instruction[:50],
                            "distance": distance,
                            "duration": duration
                        })
                
                if segments:
                    parsed_routes.append({
                        "type": "driving",
                        "title": "驾车路线",
                        "duration": int(path.get('duration', 0)) // 60,
                        "distance": int(path.get('distance', 0)),
                        "cost": 0,
                        "lines": [],
                        "segments": segments
                    })
            
            if parsed_routes:
                print(f"使用驾车路线作为备选，返回 {len(parsed_routes)} 条路线")
                return parsed_routes
    except Exception as e:
        print(f"驾车API调用失败: {e}")
    
    return []


@app.route('/api/city-stations', methods=['GET'])
def get_city_stations() -> Any:
    """获取城市的火车站和机场"""
    city: str = request.args.get('city', '') or ''
    
    stations: Dict[str, Any] = STATIONS_DB.get(city, {})
    
    return jsonify({
        "success": True,
        "trainStations": stations.get("火车站", []),
        "airports": stations.get("机场", [])
    })


@app.route('/api/distance', methods=['GET'])
def calculate_distance() -> Any:
    """计算两点间距离"""
    from_lat = request.args.get('from_lat', type=float)
    from_lng = request.args.get('from_lng', type=float)
    to_lat = request.args.get('to_lat', type=float)
    to_lng = request.args.get('to_lng', type=float)
    
    if not all([from_lat, from_lng, to_lat, to_lng]):
        return jsonify({"error": "缺少坐标参数"}), 400
    
    # 类型断言：此时这些值必定不为 None
    assert from_lat is not None and from_lng is not None and to_lat is not None and to_lng is not None
    
    import math
    R: float = 6371
    lat1, lng1 = math.radians(from_lat), math.radians(from_lng)
    lat2, lng2 = math.radians(to_lat), math.radians(to_lng)
    
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    distance = R * c
    
    return jsonify({
        "success": True,
        "distance": round(distance, 2),
        "unit": "km"
    })




@app.route('/api/rag/search', methods=['POST'])
def rag_search() -> Any:
    """RAG 检索接口"""
    data: Dict[str, Any] = request.get_json() or {}
    query: str = (data.get('query', '') or '').lower()
    
    results: List[Dict[str, Any]] = []
    for attr in ATTRACTIONS_DB:  # type: ignore
        tags: List[str] = attr.get('tags', [])
        if (query in (attr.get('name', '') or '').lower() or 
            query in (attr.get('city', '') or '').lower() or
            query in (attr.get('description', '') or '').lower() or
            any(query in tag.lower() for tag in tags)):
            results.append(attr)
    
    return jsonify({"results": results[:5]})


if __name__ == '__main__':
    print("=" * 50)
    print("TourGPT 智能旅游路线规划系统")
    print("=" * 50)
    print("访问地址: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
