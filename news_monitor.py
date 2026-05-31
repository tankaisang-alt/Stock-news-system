import os
import json
import feedparser
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI

from email_sender import send_email

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)


# ==========================
# 已发送新闻记录
# ==========================

def load_sent_news():

    if not os.path.exists("sent_news.json"):
        return []

    with open(
        "sent_news.json",
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


def save_sent_news(news):

    with open(
        "sent_news.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            news,
            f,
            ensure_ascii=False,
            indent=4
        )


# ==========================
# 获取新新闻
# ==========================

def get_new_news(stock):

    sent_news = load_sent_news()

    rss_url = (
        f"https://news.google.com/rss/search?q={stock}%20stock"
    )

    feed = feedparser.parse(rss_url)

    new_items = []

    for entry in feed.entries[:10]:

        if entry.link not in sent_news:

            new_items.append(
                {
                    "title": entry.title,
                    "link": entry.link
                }
            )

            sent_news.append(entry.link)

    save_sent_news(sent_news)

    return new_items


# ==========================
# AI分析
# ==========================

def summarize_news(stock, news_items):

    news_text = "\n".join(
        [
            item["title"]
            for item in news_items
        ]
    )

    prompt = f"""
你是一名专业投资分析师。

股票:
{stock}

相关新闻:
{news_text}

请严格输出：

【情绪】
🟢利好 / 🟡中性 / 🔴利空

【新闻摘要】
1.
2.
3.

【投资观察】
一句话总结

请使用中文。
"""

    response = client.chat.completions.create(
        model="deepseek-chat",
        temperature=0,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return (
        response
        .choices[0]
        .message.content
    )


# ==========================
# 股票列表
# ==========================

with open(
    "stocks.txt",
    "r",
    encoding="utf-8"
) as f:

    stocks = [
        line.strip()
        for line in f.readlines()
        if line.strip()
    ]


# ==========================
# 邮件HTML
# ==========================

report = f"""
<html>

<body style="
background:#f5f5f5;
padding:20px;
font-family:'Times New Roman';
">

<h1>
📈 AI Stock Intelligence Report
</h1>

<p>
更新时间：
{datetime.now().strftime('%Y-%m-%d %H:%M')}
</p>

<hr>
"""

has_news = False


# ==========================
# 每支股票
# ==========================

for stock in stocks:

    print(f"检查 {stock}")

    news_items = get_new_news(stock)

    if len(news_items) == 0:
        continue

    has_news = True

    summary = summarize_news(
        stock,
        news_items
    )

    report += f"""
    <div style="
    background:white;
    border-radius:12px;
    padding:20px;
    margin-bottom:25px;
    border:1px solid #dddddd;
    ">

    <h2>
    📊 {stock}
    </h2>

    <div style="
    white-space:pre-wrap;
    line-height:1.8;
    font-size:14px;
    ">
    {summary}
    </div>

    <div style="
    margin-top:20px;
    padding:15px;
    background:#f8f9fa;
    border-radius:10px;
    ">

    <b>
    📚 参考来源
    </b>

    <br><br>

    <ul>
    """

    for item in news_items[:5]:

        report += f"""
        <li style="
        margin-bottom:10px;
        ">

        <a
        href="{item['link']}"
        target="_blank"
        >

        {item['title']}

        </a>

        </li>
        """

    report += """
    </ul>

    </div>

    </div>
    """


report += """
</body>
</html>
"""


# ==========================
# 发邮件
# ==========================

if has_news:

    send_email(
        "📈 AI Stock Intelligence Report",
        report
    )

    print("邮件发送成功")

else:

    print("没有新新闻")