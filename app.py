import streamlit as st
import feedparser
from openai import OpenAI
import re
import json
import yfinance as yf
from dotenv import load_dotenv
import os

def load_sent_news():

    if not os.path.exists(
        "sent_news.json"
    ):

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

def get_news(stock):

    rss_url = (
        f"https://news.google.com/rss/search?q={stock}%20stock"
    )

    feed = feedparser.parse(rss_url)

    news = []

    for entry in feed.entries[:10]:

        news.append(
            {
                "title": entry.title,
                "link": entry.link
            }
        )

    return news

def get_score(summary):

    match = re.search(
        r"【评分】\s*(\d+)",
        summary
    )

    if match:
        return int(match.group(1))

    return 0

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

st.set_page_config(
    page_title="AI Stock News Monitor",
    page_icon="📈",
    layout="wide"
)

st.title("📈 AI Stock News Monitor")

ranking_placeholder = st.empty()

new_stock = st.text_input(
    "输入股票代码",
    placeholder="例如：MSFT"
)

if st.button("➕ 添加股票"):

    if new_stock:

        stock_code = new_stock.upper()

    with open(
        "stocks.txt",
        "r",
        encoding="utf-8"
    ) as f:

        existing = [
            line.strip()
            for line in f.readlines()
        ]

    if stock_code in existing:

        st.warning("该股票已存在")

    else:

        with open(
            "stocks.txt",
            "a",
            encoding="utf-8"
        ) as f:

            f.write("\n" + stock_code)

        st.success(
            f"{stock_code} 已加入持仓"
        )

        st.rerun()

if st.button("🔄 更新分析"):

    import shutil

    if os.path.exists("cache"):
        shutil.rmtree("cache")

    st.rerun()

left_col, right_col = st.columns([3, 1])

def get_stock_price(stock):

    try:

        ticker = yf.Ticker(stock)

        data = ticker.history(period="2d")

        if len(data) < 2:
            return None, None

        current_price = round(
            data["Close"].iloc[-1],
            2
        )

        previous_price = data["Close"].iloc[-2]

        change_pct = round(
            (
                current_price
                - previous_price
            )
            / previous_price
            * 100,
            2
        )

        return current_price, change_pct

    except:

        return None, None

def get_cache_file(stock):

    if os.path.isfile("cache"):
        os.remove("cache")

    os.makedirs("cache", exist_ok=True)

    return f"cache/{stock}.txt"

def summarize_news(stock, news_list):

    news_text = "\n".join(
        [
            item["title"]
            for item in news_list
        ]
    )

    prompt = f"""
你是一名专业美股分析师。

股票：
{stock}

相关新闻：
{news_text}

请输出：

【评分】
0-10分

【情绪】
🟢利好
🟡中性
🔴利空

【原因】
3个要点

【风险】
最大风险

【投资观察】
一句话结论

评分标准：

9-10 = 非常值得关注
7-8 = 值得关注
5-6 = 一般
3-4 = 风险较高
0-2 = 非常负面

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

    return response.choices[0].message.content

ranking = []
with open("stocks.txt", "r", encoding="utf-8") as f:
    stocks = [
        line.strip()
        for line in f.readlines()
        if line.strip()
    ]

with left_col:

    for stock in stocks:

        col1, col2 = st.columns([8, 1])

        with col1:
            st.subheader(f"📊 {stock}")
            price, change_pct = get_stock_price(stock)

        if price:

            if change_pct > 0:

                st.success(
                    f"💰 ${price}  ▲ {change_pct}%"
                )

            elif change_pct < 0:

                st.error(
                    f"💰 ${price}  ▼ {abs(change_pct)}%"
                )

            else:

                st.info(
                    f"💰 ${price}"
                )
        with col2:
            delete = st.button(
                "❌",
                key=f"delete_{stock}"
            )

        if delete:

            stocks.remove(stock)

            with open(
                "stocks.txt",
                "w",
                encoding="utf-8"
            ) as f:

                for s in stocks:
                    f.write(s + "\n")

            cache_file = get_cache_file(stock)

            if os.path.exists(cache_file):
                os.remove(cache_file)

            st.rerun()

        news_list = get_news(stock)

        if len(news_list) == 0:

            st.warning("暂无新闻")
            st.divider()
            continue

        with st.spinner(f"AI分析 {stock} 中..."):

            cache_file = get_cache_file(stock)

            if os.path.exists(cache_file):

                with open(
                    cache_file,
                    "r",
                    encoding="utf-8"
                ) as f:

                    summary = f.read()

            else:

                summary = summarize_news(
                    stock,
                    news_list
                )

                with open(
                    cache_file,
                    "w",
                    encoding="utf-8"
                ) as f:

                    f.write(summary)
        score = get_score(summary)

        ranking.append(
            (stock, score)
        )

        if score >= 8:
            st.success(f"🚀 高优先级 ({score}/10)")

        elif score >= 6:
            st.warning(f"📈 值得关注 ({score}/10)")

        else:
            st.error(f"⚠️ 风险较高 ({score}/10)")

        if "🟢利好" in summary:
            st.success("🟢 利好")

        elif "🔴利空" in summary:
            st.error("🔴 利空")

        elif "🟡中性" in summary:
            st.warning("🟡 中性")

        else:
            st.info("⚪ 未识别情绪")

        st.markdown(summary)

        with st.expander("📚 新闻来源"):

            for item in news_list:

                st.markdown(
                    f"""
                <div style="
                font-family:'Times New Roman';
                font-size:12pt;
                line-height:1.4;
                ">

                <div style="
                font-weight:bold;
                margin-bottom:8px;
                ">
                {item['title']}
                </div>

                <div>
                🔗 <a href="{item['link']}" target="_blank">
                打开原始文章
                </a>
                </div>

                </div>

                <hr>
                """,
                    unsafe_allow_html=True
                )

        st.divider()

    ranking.sort(
        key=lambda x: x[1],
        reverse=True
    )

    ranking_text = "🏆 今日股票排行榜\n\n"

    for i, (stock, score) in enumerate(ranking):

        if i == 0:
            medal = "🥇"

        elif i == 1:
            medal = "🥈"

        elif i == 2:
            medal = "🥉"

        else:
            medal = "📈"

        ranking_text += (
            f"{medal} {stock} ({score}/10)\n"
        )

    with right_col:

        st.subheader("🏆 今日股票排行榜")

        for stock, score in ranking:

            st.write(
                f"{stock} | {score}/10"
            )