# -*- coding: utf-8 -*-
"""生成细粒度意图评测集（构造式：每类 25 条 = 5 个主语 × 5 个句式）。

输出：
  data/eval/intent-cases-500.json          全量 500 条
  data/eval/intent-cases-500.batch1.json   第 1 批（167 条）
  data/eval/intent-cases-500.batch2.json   第 2 批（167 条）
  data/eval/intent-cases-500.batch3.json   第 3 批（166 条）

注意：单次 /eval/run 的 intent_cases 上限是 200 条，所以必须分批提交。
"""

import json
import os

# ── 每个意图类别：5 个主语 + 5 个句式 = 25 条 ────────────────────────────────
# 句式里的 {n} 会被替换成主语；同一类内保证 25 条互不重复。
SPECS = {
    "query": {
        "subjects": ["会员权益", "服务开通范围", "客服工作时间", "套餐包含的功能", "企业版价格"],
        "frames": ["{n}是什么样的？", "我想了解一下{n}", "请问{n}怎么查？", "{n}在哪里能看到说明", "能介绍一下{n}吗"],
    },
    "complaint": {
        "subjects": ["客服态度", "排队等太久", "推送广告太多", "界面做得太乱", "承诺的优惠没兑现"],
        "frames": ["我要投诉你们的{n}", "{n}这个问题我很不满意", "你们{n}也太差了吧", "对{n}表示强烈不满", "{n}让我很生气"],
    },
    "request": {
        "subjects": ["修改收货地址", "补开一份盖章证明", "加急处理我的工单", "换绑手机号码", "取消自动续费"],
        "frames": ["帮我{n}", "麻烦给我{n}", "我要申请{n}", "能不能现在{n}", "请协助我{n}"],
    },
    "greeting": {
        "subjects": ["你好", "在吗", "早上好", "晚上好", "哈喽"],
        "frames": ["{n}", "{n}，有人在吗", "{n}，我想问点事", "{n}，打扰一下", "{n}在不在"],
    },
    "escalation": {
        "subjects": ["升级处理", "找你们主管", "投诉到监管部门", "走内部升级流程", "让上级来接手"],
        "frames": ["我要{n}", "这事必须{n}", "请给我{n}", "不解决我就要{n}", "现在立刻{n}"],
    },
    "technical": {
        "subjects": ["页面加载失败", "接口返回异常", "功能点击没反应", "数据同步出错", "系统卡顿"],
        "frames": ["{n}是什么原因", "{n}怎么排查", "遇到{n}了怎么办", "{n}一直存在", "{n}能修一下吗"],
    },
    "billing": {
        "subjects": ["本期账单金额", "月度扣费规则", "套餐资费标准", "账单明细", "续费价格"],
        "frames": ["{n}是多少", "帮我核对一下{n}", "{n}怎么看", "{n}为什么变了", "我想问{n}"],
    },
    "account": {
        "subjects": ["修改登录密码", "注册新账号", "绑定邮箱", "注销账号", "实名认证"],
        "frames": ["怎么{n}", "我想{n}", "{n}的入口在哪", "帮我{n}一下", "请问如何{n}"],
    },
    "feedback": {
        "subjects": ["这次的服务", "客服小姐姐的处理", "你们的响应速度", "新版本体验", "售后流程"],
        "frames": ["{n}很不错，点赞", "{n}挺好的，谢谢", "给{n}一个好评", "{n}让我很满意", "{n}值得表扬"],
    },
    "order_status": {
        "subjects": ["订单", "我的订单", "这笔订单", "刚下单的订单", "预售订单"],
        "frames": ["{n}现在什么状态", "{n}到哪一步了", "{n}审核通过了吗", "帮我查下{n}进度", "{n}什么时候能完成"],
    },
    "logistics": {
        "subjects": ["快递", "普通快递", "顺丰件", "同城配送", "大件物流"],
        "frames": ["{n}一般几天能到", "{n}运费怎么算", "{n}支持送货上门吗", "{n}能指定时间派送吗", "{n}的发货时效是多久"],
    },
    "logistics_lost": {
        "subjects": ["快递五天没更新了", "物流信息一直停在中转站", "这个件三天没动静", "包裹查不到轨迹", "快递卡在分拨中心一周"],
        "frames": ["{n}，是不是丢件了", "{n}，我怀疑丢件", "{n}，帮我查查是不是丢了", "{n}，会不会已经丢件", "{n}，这个件还找得到吗"],
    },
    "logistics_damage": {
        "subjects": ["外包装被压坏了", "商品收到时已经碎了", "箱子破损里面的货漏了", "收到的货外壳凹陷", "件被摔变形了"],
        "frames": ["{n}，怎么理赔", "{n}，这个能赔吗", "{n}，我要申请破损赔付", "{n}，这种情况怎么处理", "{n}，算运输破损吗"],
    },
    "refund": {
        "subjects": ["这笔订单", "刚买的东西", "会员费", "多买的商品", "不想要的套餐"],
        "frames": ["{n}我要退款", "{n}能退吗", "{n}退款什么时候到账", "帮我申请{n}的退款", "{n}我想退货退款"],
    },
    "invoice": {
        "subjects": ["增值税专票", "电子发票", "公司抬头发票", "上月消费的发票", "补开的发票"],
        "frames": ["{n}怎么开", "我要申请{n}", "{n}什么时候能寄出", "帮我补开{n}", "{n}抬头能改吗"],
    },
    "payment_issue": {
        "subjects": ["同一笔订单被扣了两次", "支付一直失败", "付款后订单没生成", "花呗支付报错", "余额被扣了但没到账"],
        "frames": ["{n}，怎么回事", "{n}，帮我查一下", "{n}，钱能退回来吗", "{n}，是什么原因", "{n}，这个要怎么处理"],
    },
    "account_security": {
        "subjects": ["账号在异地登录", "密码好像被别人改了", "账号被盗刷了", "收到异常登录提醒", "账号被陌生设备绑定"],
        "frames": ["{n}，怎么办", "{n}，我很担心", "{n}，能冻结账号吗", "{n}，是不是被盗了", "{n}，需要报警吗"],
    },
    "technical_login": {
        "subjects": ["登录一直提示密码错误", "验证码收不到", "扫码登录没反应", "登录页一直转圈", "账号登录被拦截"],
        "frames": ["{n}，怎么解决", "{n}，是什么问题", "{n}，麻烦帮我看看", "{n}，一直登不进去", "{n}，是不是系统故障"],
    },
    "technical_crash": {
        "subjects": ["App 一打开就闪退", "页面报 500 错误", "客户端崩溃了", "点了就白屏", "运行时报错码 E1024"],
        "frames": ["{n}，怎么办", "{n}，怎么排查", "{n}，能修吗", "{n}，是什么原因", "{n}，麻烦尽快处理"],
    },
    "human_handoff": {
        "subjects": ["人工客服", "真人客服", "在线人工", "电话客服", "售后专员"],
        "frames": ["帮我转{n}", "我要找{n}", "能接{n}吗", "请转接{n}", "我要和{n}说话"],
    },
}


def build():
    cases = []
    for intent, spec in SPECS.items():
        got = 0
        for noun in spec["subjects"]:
            for frame in spec["frames"]:
                msg = frame.format(n=noun).strip()
                cases.append({"message": msg, "expected_intent": intent})
                got += 1
        assert got == len(spec["subjects"]) * len(spec["frames"]), intent
    # 去重校验
    seen = set()
    dup = []
    for c in cases:
        if c["message"] in seen:
            dup.append(c["message"])
        seen.add(c["message"])
    assert not dup, f"存在重复用例: {dup[:3]}"
    return cases


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(root, "data", "eval")
    os.makedirs(out_dir, exist_ok=True)

    cases = build()
    total = len(cases)
    print(f"生成用例总数: {total}，类别数: {len(SPECS)}")

    full = {"intent_cases": cases}
    with open(os.path.join(out_dir, "intent-cases-500.json"), "w", encoding="utf-8") as f:
        json.dump(full, f, ensure_ascii=False, indent=2)

    # 按 200 上限分批：167 / 167 / 166
    sizes = [167, 167, total - 334]
    idx = 0
    for i, size in enumerate(sizes, start=1):
        chunk = cases[idx: idx + size]
        idx += size
        path = os.path.join(out_dir, f"intent-cases-500.batch{i}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"intent_cases": chunk, "dialog_cases": []}, f, ensure_ascii=False, indent=2)
        print(f"batch{i}: {len(chunk)} 条 → {path}")

    # 每类条数概览
    from collections import Counter
    dist = Counter(c["expected_intent"] for c in cases)
    print("每类条数:", dict(dist))


if __name__ == "__main__":
    main()
