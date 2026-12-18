"""Synthetic listing data for the chapter 17 embedding/contrastive labs.

The catalogue is a teaching set: 100 product families, four paraphrased
listings per family, four categories with 25 families each.  Twenty families
are accessories (for example a wrist rest) paired with a main product family
(for example a mechanical keyboard) so the test set contains natural hard
negatives.  Nothing here is platform data.
"""

from __future__ import annotations

import csv
import json
import random
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

CATEGORIES = ("数码", "图书", "生活用品", "家具")
CONDITIONS = ("九成新", "八成新", "全新")
CONDITION_DESC = {
    "九成新": "九成新，正常使用痕迹",
    "八成新": "八成新，边角有磨损",
    "全新": "全新未拆封",
}
REASONS = ("换新了", "毕业搬宿舍", "升级设备", "用不上了", "买重了")
HANDOVERS = ("可当面验货", "支持自提", "同城可送", "介意勿拍")


@dataclass(frozen=True)
class Attribute:
    label: str
    values: tuple[str, ...]


@dataclass(frozen=True)
class ProductSpec:
    name: str
    names: tuple[str, ...]
    model: str
    attrs: tuple[Attribute, ...]
    context: str


@dataclass(frozen=True)
class AccessorySpec:
    name: str
    names: tuple[str, ...]
    attrs: tuple[Attribute, ...]
    context: str


@dataclass(frozen=True)
class Listing:
    listing_id: str
    family_id: str
    title: str
    desc: str
    category: str
    condition: str
    is_accessory: int
    confusable_with: str


@dataclass(frozen=True)
class Family:
    family_id: str
    category: str
    name: str
    is_accessory: int
    confusable_with: str
    listings: tuple[Listing, ...]


def _a(label: str, *values: str) -> Attribute:
    return Attribute(label=label, values=tuple(values))


CATEGORY_ATTRS: dict[str, tuple[Attribute, Attribute]] = {
    "数码": (_a("颜色", "黑色", "深灰", "银色"), _a("配件", "全套", "含线材", "带说明书")),
    "图书": (_a("装帧", "平装", "软皮", "普通装"), _a("开本", "16开", "大16开", "16K")),
    "生活用品": (_a("颜色", "白色", "米白", "奶白"), _a("规格", "标准款", "大号", "常规款")),
    "家具": (_a("材质", "实木", "木质", "原木"), _a("颜色", "原木色", "浅木色", "胡桃色")),
}
ACCESSORY_ATTRS: dict[str, tuple[Attribute, Attribute]] = {
    "数码": (_a("颜色", "灰色", "深灰", "浅灰"), _a("材质", "硅胶", "软硅胶", "橡胶")),
    "图书": (_a("装帧", "平装", "软皮", "普通装"), _a("开本", "16开", "大16开", "16K")),
    "生活用品": (_a("颜色", "白色", "米白", "奶白"), _a("规格", "标准款", "大号", "常规款")),
    "家具": (_a("材质", "实木", "木质", "原木"), _a("颜色", "原木色", "浅木色", "胡桃色")),
}


def _p(category: str, name: str, names: tuple[str, ...], model: str, context: str) -> ProductSpec:
    return ProductSpec(name, names, model, CATEGORY_ATTRS[category], context)


def _acc(category: str, name: str, names: tuple[str, ...], context: str) -> AccessorySpec:
    return AccessorySpec(name, names, ACCESSORY_ATTRS[category], context)


PRODUCTS: dict[str, tuple[ProductSpec, ...]] = {
    "数码": (
        _p("数码", "机械键盘", ("机械键盘", "键盘", "游戏键盘", "办公键盘"), "K87", "打字手感正常"),
        _p("数码", "无线鼠标", ("无线鼠标", "鼠标", "蓝牙鼠标", "办公鼠标"), "M20", "按键灵敏"),
        _p("数码", "蓝牙耳机", ("蓝牙耳机", "耳机", "无线耳机", "降噪耳机"), "A100", "续航正常"),
        _p("数码", "便携显示器", ("便携显示器", "显示器", "外接屏", "副屏"), "D15", "屏幕无坏点"),
        _p("数码", "游戏手柄", ("游戏手柄", "手柄", "无线手柄", "游戏控制器"), "G7", "摇杆不漂移"),
        _p(
            "数码",
            "移动电源",
            ("移动电源", "充电宝", "便携电源", "大容量充电宝"),
            "P10",
            "容量正常",
        ),
        _p("数码", "蓝牙音箱", ("蓝牙音箱", "音箱", "无线音箱", "便携音箱"), "S30", "声音正常"),
        _p("数码", "智能手表", ("智能手表", "手表", "运动手表", "智能表"), "W5", "表带完好"),
        _p(
            "数码",
            "摄像头",
            ("摄像头", "电脑摄像头", "网络摄像头", "直播摄像头"),
            "C20",
            "画面清晰",
        ),
        _p(
            "数码", "路由器", ("路由器", "无线路由器", "WiFi路由器", "网络路由器"), "R6", "信号稳定"
        ),
        _p("数码", "U盘", ("U盘", "优盘", "闪存盘", "USB盘"), "U64", "读写正常"),
        _p("数码", "硬盘盒", ("硬盘盒", "移动硬盘盒", "硬盘外壳", "外接盒"), "H2", "接口正常"),
        _p("数码", "手机支架", ("手机支架", "支架", "桌面支架", "懒人支架"), "T3", "夹持稳固"),
        _p("数码", "充电器", ("充电器", "快充头", "电源适配器", "充电头"), "C65", "充电正常"),
        _p("数码", "数据线", ("数据线", "充电线", "Type-C线", "连接线"), "L2", "接触良好"),
        _p(
            "数码",
            "电子书阅读器",
            ("电子书阅读器", "电纸书", "阅读器", "电子书"),
            "E10",
            "屏幕无划痕",
        ),
        _p("数码", "游戏机", ("游戏机", "掌机", "游戏主机", "便携游戏机"), "G30", "按键正常"),
        _p("数码", "麦克风", ("麦克风", "话筒", "录音麦克风", "直播麦克风"), "M5", "收音正常"),
        _p("数码", "绘图板", ("绘图板", "手绘板", "数位板", "画板"), "D10", "压感正常"),
        _p("数码", "智能灯泡", ("智能灯泡", "灯泡", "智能灯", "LED灯泡"), "B8", "亮度和联网正常"),
    ),
    "图书": (
        _p(
            "图书",
            "高等数学教材",
            ("高等数学教材", "高数教材", "高等数学书", "高数课本"),
            "第三版",
            "无笔记无划线",
        ),
        _p(
            "图书",
            "线性代数教材",
            ("线性代数教材", "线代教材", "线性代数书", "线代课本"),
            "第三版",
            "少量铅笔痕迹",
        ),
        _p(
            "图书",
            "Python编程书",
            ("Python编程书", "Python书", "Python教材", "编程入门书"),
            "第2版",
            "代码页干净",
        ),
        _p("图书", "英语词典", ("英语词典", "词典", "英汉词典", "英语字典"), "第5版", "书角平整"),
        _p(
            "图书",
            "考研政治书",
            ("考研政治书", "政治书", "考研政治教材", "政治复习书"),
            "2025版",
            "重点有标注",
        ),
        _p(
            "图书",
            "数据结构教材",
            ("数据结构教材", "数据结构书", "数据结构课本", "数据结构"),
            "第3版",
            "无缺页",
        ),
        _p(
            "图书",
            "操作系统教材",
            ("操作系统教材", "操作系统书", "操作系统课本", "OS教材"),
            "第4版",
            "笔记较少",
        ),
        _p(
            "图书",
            "计算机网络教材",
            ("计算机网络教材", "网络教材", "计算机网络书", "网络课本"),
            "第7版",
            "无划线",
        ),
        _p(
            "图书",
            "数据库系统教材",
            ("数据库系统教材", "数据库教材", "数据库书", "数据库课本"),
            "第5版",
            "附光盘",
        ),
        _p("图书", "算法导论", ("算法导论", "算法书", "算法教材", "算法基础"), "第3版", "书脊完好"),
        _p(
            "图书",
            "经济学原理",
            ("经济学原理", "经济学教材", "经济学书", "经济学课本"),
            "第8版",
            "无笔记",
        ),
        _p(
            "图书",
            "心理学导论",
            ("心理学导论", "心理学教材", "心理学书", "心理学课本"),
            "第4版",
            "少量荧光笔",
        ),
        _p(
            "图书",
            "中国文学史",
            ("中国文学史", "文学史教材", "文学史", "中国文学教材"),
            "第2版",
            "全套四册",
        ),
        _p(
            "图书",
            "世界历史",
            ("世界历史", "世界史教材", "世界历史书", "世界史"),
            "第3版",
            "无缺页",
        ),
        _p(
            "图书",
            "哲学导论",
            ("哲学导论", "哲学教材", "哲学书", "哲学课本"),
            "第2版",
            "页边有批注",
        ),
        _p(
            "图书",
            "统计学教材",
            ("统计学教材", "统计教材", "统计学书", "统计课本"),
            "第6版",
            "附习题答案",
        ),
        _p(
            "图书",
            "机器学习教材",
            ("机器学习教材", "机器学习书", "机器学习课本", "ML教材"),
            "第2版",
            "无笔记",
        ),
        _p(
            "图书",
            "深度学习教材",
            ("深度学习教材", "深度学习书", "深度学习课本", "花书"),
            "第1版",
            "书角轻微磨损",
        ),
        _p("图书", "日语教材", ("日语教材", "日语书", "日语课本", "初级日语"), "第2版", "附音频码"),
        _p("图书", "法语教材", ("法语教材", "法语书", "法语课本", "初级法语"), "第1版", "无笔记"),
    ),
    "生活用品": (
        _p("生活用品", "电热水壶", ("电热水壶", "热水壶", "烧水壶", "电水壶"), "1.5L", "烧水正常"),
        _p(
            "生活用品",
            "迷你冰箱",
            ("迷你冰箱", "小冰箱", "宿舍冰箱", "冷藏冰箱"),
            "20L",
            "制冷正常",
        ),
        _p("生活用品", "台灯", ("台灯", "护眼台灯", "书桌灯", "LED台灯"), "A3", "亮度可调"),
        _p("生活用品", "电动牙刷", ("电动牙刷", "牙刷", "声波牙刷", "充电牙刷"), "T5", "震动正常"),
        _p(
            "生活用品",
            "咖啡机",
            ("咖啡机", "意式咖啡机", "胶囊咖啡机", "家用咖啡机"),
            "C3",
            "萃取正常",
        ),
        _p("生活用品", "保温杯", ("保温杯", "水杯", "不锈钢杯", "随行杯"), "500ml", "保温正常"),
        _p("生活用品", "电饭煲", ("电饭煲", "电饭锅", "迷你电饭煲", "小电饭锅"), "2L", "煮饭正常"),
        _p(
            "生活用品",
            "吹风机",
            ("吹风机", "电吹风", "负离子吹风机", "大风力吹风机"),
            "F2",
            "风力正常",
        ),
        _p(
            "生活用品",
            "加湿器",
            ("加湿器", "桌面加湿器", "雾化加湿器", "家用加湿器"),
            "3L",
            "喷雾正常",
        ),
        _p("生活用品", "空气炸锅", ("空气炸锅", "炸锅", "无油炸锅", "家用炸锅"), "4L", "加热正常"),
        _p("生活用品", "电风扇", ("电风扇", "风扇", "落地扇", "桌面风扇"), "F12", "三档正常"),
        _p(
            "生活用品", "挂烫机", ("挂烫机", "熨烫机", "蒸汽挂烫机", "手持挂烫机"), "G1", "蒸汽正常"
        ),
        _p("生活用品", "体重秤", ("体重秤", "电子秤", "人体秤", "称重秤"), "B2", "读数准确"),
        _p("生活用品", "收纳箱", ("收纳箱", "储物箱", "整理箱", "塑料收纳箱"), "50L", "箱体完好"),
        _p("生活用品", "晾衣架", ("晾衣架", "衣架", "折叠晾衣架", "落地晾衣架"), "X1", "折叠正常"),
        _p("生活用品", "洗衣液", ("洗衣液", "洗衣剂", "洗衣凝珠", "衣物清洁剂"), "2kg", "未开封"),
        _p("生活用品", "雨伞", ("雨伞", "折叠伞", "晴雨伞", "自动伞"), "8骨", "伞骨完好"),
        _p("生活用品", "背包", ("背包", "双肩包", "书包", "通勤包"), "20L", "拉链正常"),
        _p("生活用品", "餐具套装", ("餐具套装", "餐具", "碗筷套装", "家用餐具"), "4件套", "无缺口"),
        _p("生活用品", "香薰机", ("香薰机", "香薰加湿器", "精油机", "扩香机"), "200ml", "喷雾正常"),
    ),
    "家具": (
        _p("家具", "书桌", ("书桌", "写字桌", "学习桌", "电脑书桌"), "Z1", "桌面无划痕"),
        _p("家具", "办公椅", ("办公椅", "电脑椅", "靠背椅", "转椅"), "Y2", "升降正常"),
        _p("家具", "书架", ("书架", "书柜", "置物架", "简易书架"), "S3", "层板完好"),
        _p("家具", "衣柜", ("衣柜", "衣橱", "简易衣柜", "收纳衣柜"), "G4", "柜门正常"),
        _p("家具", "沙发", ("沙发", "布艺沙发", "双人沙发", "小沙发"), "F5", "坐垫饱满"),
        _p("家具", "床架", ("床架", "床", "单人床", "木质床架"), "C6", "结构稳固"),
        _p("家具", "床头柜", ("床头柜", "床边柜", "小柜子", "床头小柜"), "C7", "抽屉正常"),
        _p("家具", "餐桌", ("餐桌", "饭桌", "小餐桌", "折叠餐桌"), "Z8", "桌面完好"),
        _p("家具", "餐椅", ("餐椅", "椅子", "木椅", "靠背餐椅"), "Y9", "椅腿稳固"),
        _p("家具", "茶几", ("茶几", "小茶几", "客厅茶几", "矮桌"), "C10", "台面无损"),
        _p("家具", "鞋柜", ("鞋柜", "鞋架", "门口鞋柜", "收纳鞋柜"), "X11", "层板齐全"),
        _p("家具", "电视柜", ("电视柜", "电视桌", "客厅电视柜", "矮柜"), "D12", "柜门完好"),
        _p("家具", "梳妆台", ("梳妆台", "化妆台", "梳妆桌", "化妆桌"), "S13", "镜面完好"),
        _p("家具", "落地灯", ("落地灯", "立灯", "客厅落地灯", "阅读灯"), "L14", "灯罩完好"),
        _p("家具", "衣帽架", ("衣帽架", "衣架", "挂衣架", "立式衣帽架"), "Y15", "挂钩齐全"),
        _p("家具", "折叠床", ("折叠床", "单人折叠床", "行军床", "简易床"), "Z16", "折叠正常"),
        _p("家具", "懒人沙发", ("懒人沙发", "豆袋沙发", "单人沙发", "休闲沙发"), "L17", "外套可拆"),
        _p("家具", "电脑桌", ("电脑桌", "电竞桌", "书桌", "台式电脑桌"), "D18", "桌面平整"),
        _p("家具", "储物凳", ("储物凳", "收纳凳", "凳子", "储物椅"), "C19", "开合正常"),
        _p("家具", "屏风", ("屏风", "隔断屏风", "折叠屏风", "遮挡屏风"), "P20", "连接件完好"),
    ),
}

ACCESSORIES: dict[str, AccessorySpec] = {
    "机械键盘": _acc("数码", "键盘腕托", ("键盘腕托", "腕托", "键盘手托", "手托"), "表面无破损"),
    "无线鼠标": _acc(
        "数码", "鼠标防滑贴", ("鼠标防滑贴", "防滑贴", "鼠标贴", "握把贴"), "粘性正常"
    ),
    "蓝牙耳机": _acc("数码", "耳机保护壳", ("耳机保护壳", "耳机壳", "保护壳", "耳机套"), "无裂纹"),
    "便携显示器": _acc(
        "数码", "显示器收纳包", ("显示器收纳包", "收纳包", "显示器包", "便携包"), "拉链正常"
    ),
    "游戏手柄": _acc("数码", "手柄硅胶套", ("手柄硅胶套", "硅胶套", "手柄套", "保护套"), "无发黄"),
    "高等数学教材": _acc(
        "图书", "高等数学习题册", ("高等数学习题册", "习题册", "高数习题集", "练习册"), "无书写"
    ),
    "线性代数教材": _acc(
        "图书", "线性代数辅导书", ("线性代数辅导书", "辅导书", "线代辅导", "学习指导"), "无缺页"
    ),
    "Python编程书": _acc(
        "图书", "Python练习册", ("Python练习册", "练习册", "编程习题集", "Python题册"), "代码页干净"
    ),
    "英语词典": _acc(
        "图书", "英语词汇卡", ("英语词汇卡", "词汇卡", "单词卡", "背单词卡片"), "卡片齐全"
    ),
    "考研政治书": _acc(
        "图书", "考研政治笔记", ("考研政治笔记", "政治笔记", "考研笔记", "复习笔记"), "字迹工整"
    ),
    "电热水壶": _acc("生活用品", "水壶滤芯", ("水壶滤芯", "滤芯", "过滤芯", "除垢滤芯"), "未拆封"),
    "迷你冰箱": _acc(
        "生活用品", "冰箱收纳盒", ("冰箱收纳盒", "收纳盒", "冰箱盒", "保鲜盒"), "无裂痕"
    ),
    "台灯": _acc("生活用品", "台灯灯泡", ("台灯灯泡", "灯泡", "LED灯泡", "替换灯泡"), "亮度正常"),
    "电动牙刷": _acc("生活用品", "牙刷头", ("牙刷头", "刷头", "替换刷头", "电动刷头"), "未拆封"),
    "咖啡机": _acc("生活用品", "咖啡滤纸", ("咖啡滤纸", "滤纸", "咖啡纸", "过滤纸"), "未受潮"),
    "书桌": _acc("家具", "桌垫", ("桌垫", "桌面垫", "写字垫", "大桌垫"), "无折痕"),
    "办公椅": _acc("家具", "椅套", ("椅套", "椅子套", "办公椅套", "座套"), "可拆洗"),
    "书架": _acc("家具", "书立", ("书立", "书挡", "挡书板", "书架书立"), "成对齐全"),
    "衣柜": _acc("家具", "衣柜收纳盒", ("衣柜收纳盒", "收纳盒", "衣物收纳盒", "衣柜盒"), "无破损"),
    "沙发": _acc("家具", "沙发套", ("沙发套", "沙发罩", "沙发垫套", "保护套"), "可拆洗"),
}


def _listing_texts(
    spec: ProductSpec | AccessorySpec,
    model: str,
    family_index: int,
    rng: random.Random,
) -> tuple[tuple[str, str, str], ...]:
    conditions = ["九成新", "八成新", "全新", "九成新"]
    rng.shuffle(conditions)
    rows: list[tuple[str, str, str]] = []
    for i in range(4):
        name = spec.names[i % len(spec.names)]
        attr1 = spec.attrs[0]
        attr2 = spec.attrs[1]
        a1 = attr1.values[(i + family_index) % len(attr1.values)]
        a2 = attr2.values[(i * 2 + family_index) % len(attr2.values)]
        condition = conditions[i]
        if i == 0:
            title = f"{model} {name} {a1} {a2} {condition}"
        elif i == 1:
            title = f"{condition}{name} {a1} 自用"
        elif i == 2:
            title = f"出{name} {a2} {condition} 功能正常"
        else:
            title = f"{name} {model} {condition} {a1} 可小刀"
        attr_sentence = f"{attr1.label}{a1}、{attr2.label}{a2}"
        condition_sentence = CONDITION_DESC[condition]
        reason = REASONS[(i + family_index) % len(REASONS)]
        handover = HANDOVERS[(i * 2 + family_index) % len(HANDOVERS)]
        if i == 0:
            desc = f"{reason}，{name}{attr_sentence}，{condition_sentence}，{handover}。"
        elif i == 1:
            desc = f"{name}，{attr_sentence}；{condition_sentence}。{reason}，{handover}。"
        elif i == 2:
            desc = f"自用{name}，{attr_sentence}，{condition_sentence}；{spec.context}。"
        else:
            desc = f"{reason}出{name}，{condition_sentence}，{attr_sentence}，{handover}。"
        rows.append((title, desc, condition))
    return tuple(rows)


def make_dataset(seed: int = 1701) -> tuple[list[Listing], list[Family]]:
    """Build the 400 listings and 100 families deterministically."""
    rng = random.Random(seed)
    listings: list[Listing] = []
    families: list[Family] = []
    family_no = 0
    listing_no = 0
    for category in CATEGORIES:
        for product_index, spec in enumerate(PRODUCTS[category]):
            family_no += 1
            main_family_id = f"FAM{family_no:03d}"
            paired = product_index < 5
            accessory_family_id = ""
            if paired:
                family_no += 1
                accessory_family_id = f"FAM{family_no:03d}"
            main_rows = _listing_texts(spec, spec.model, product_index, rng)
            main_listings: list[Listing] = []
            for title, desc, condition in main_rows:
                listing_no += 1
                main_listings.append(
                    Listing(
                        listing_id=f"SM{listing_no:04d}",
                        family_id=main_family_id,
                        title=title,
                        desc=desc,
                        category=category,
                        condition=condition,
                        is_accessory=0,
                        confusable_with=accessory_family_id,
                    )
                )
            families.append(
                Family(
                    main_family_id,
                    category,
                    spec.name,
                    0,
                    accessory_family_id,
                    tuple(main_listings),
                )
            )
            listings.extend(main_listings)
            if paired:
                acc = ACCESSORIES[spec.name]
                acc_rows = _listing_texts(acc, spec.model, product_index + 7, rng)
                acc_listings: list[Listing] = []
                for title, desc, condition in acc_rows:
                    listing_no += 1
                    acc_listings.append(
                        Listing(
                            listing_id=f"SM{listing_no:04d}",
                            family_id=accessory_family_id,
                            title=title,
                            desc=desc,
                            category=category,
                            condition=condition,
                            is_accessory=1,
                            confusable_with=main_family_id,
                        )
                    )
                families.append(
                    Family(
                        accessory_family_id,
                        category,
                        acc.name,
                        1,
                        main_family_id,
                        tuple(acc_listings),
                    )
                )
                listings.extend(acc_listings)
    return listings, families


def family_split(families: Iterable[Family], seed: int = 1702) -> dict[str, str]:
    """Split families 60/20/20, keeping confusable pairs in one split."""
    items = list(families)
    mapping: dict[str, str] = {}
    for category_index, category in enumerate(CATEGORIES):
        mains = [
            family for family in items if family.category == category and family.is_accessory == 0
        ]
        pairs = [
            (family.family_id, family.confusable_with) for family in mains if family.confusable_with
        ]
        standalone = [family.family_id for family in mains if not family.confusable_with]
        rng = random.Random(seed + category_index)
        rng.shuffle(pairs)
        rng.shuffle(standalone)
        for unit in pairs[:3]:
            for family_id in unit:
                mapping[family_id] = "train"
        for unit in pairs[3:4]:
            for family_id in unit:
                mapping[family_id] = "val"
        for unit in pairs[4:5]:
            for family_id in unit:
                mapping[family_id] = "test"
        for family_id in standalone[:9]:
            mapping[family_id] = "train"
        for family_id in standalone[9:12]:
            mapping[family_id] = "val"
        for family_id in standalone[12:15]:
            mapping[family_id] = "test"
    return mapping


def item_split(listings: Iterable[Listing], seed: int = 1702) -> dict[str, str]:
    """A deliberately wrong item-level split used only for the leakage lab."""
    ids = [listing.listing_id for listing in listings]
    random.Random(seed + 99).shuffle(ids)
    mapping: dict[str, str] = {}
    for index, listing_id in enumerate(ids):
        if index < 240:
            split = "train"
        elif index < 320:
            split = "val"
        else:
            split = "test"
        mapping[listing_id] = split
    return mapping


def select_split(listings: Iterable[Listing], mapping: dict[str, str], split: str) -> list[Listing]:
    return [listing for listing in listings if mapping.get(listing.listing_id) == split]


def family_select(
    listings: Iterable[Listing], mapping: dict[str, str], split: str
) -> list[Listing]:
    return [listing for listing in listings if mapping.get(listing.family_id) == split]


def positive_pairs(listings: Iterable[Listing]) -> list[tuple[Listing, Listing]]:
    by_family: dict[str, list[Listing]] = {}
    for listing in listings:
        by_family.setdefault(listing.family_id, []).append(listing)
    pairs: list[tuple[Listing, Listing]] = []
    for family_id in sorted(by_family):
        items = sorted(by_family[family_id], key=lambda item: item.listing_id)
        pairs.extend(combinations(items, 2))
    return pairs


def write_listings(listings: Iterable[Listing], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "listing_id",
        "family_id",
        "title",
        "desc",
        "category",
        "condition",
        "is_accessory",
        "confusable_with",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for listing in listings:
            writer.writerow({field: getattr(listing, field) for field in fields})


def write_summary(
    listings: list[Listing],
    families: list[Family],
    mapping: dict[str, str],
    path: Path,
    seeds: dict[str, int],
) -> None:
    counts: dict[str, dict[str, int]] = {}
    for split in ("train", "val", "test"):
        split_listings = family_select(listings, mapping, split)
        split_families = {listing.family_id for listing in split_listings}
        counts[split] = {
            "families": len(split_families),
            "listings": len(split_listings),
        }
    per_category = {
        category: sum(1 for family in families if family.category == category)
        for category in CATEGORIES
    }
    summary = {
        "count": len(listings),
        "families": len(families),
        "family_size": 4,
        "per_category": per_category,
        "main_families": sum(1 for family in families if family.is_accessory == 0),
        "accessory_families": sum(1 for family in families if family.is_accessory == 1),
        "confusable_pairs": sum(1 for family in families if family.is_accessory == 1),
        "splits": counts,
        "train_positive_pairs": 6 * counts["train"]["families"],
        "test_queries": counts["test"]["listings"],
        "test_candidates_per_query": counts["test"]["listings"] - 1,
        "seeds": seeds,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
