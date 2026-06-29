import pandas as pd
import streamlit as st
import random
import re
import requests
from datetime import datetime

st.set_page_config(page_title="核医学5択アプリ", layout="centered")

GAS_URL = "https://script.google.com/macros/s/AKfycbxlmv_xCOTQWc5hbqAqrrRNbKcu96P9o7OYi2Aig0O5843378PN97wVITRwevj82HJP/exec"

def save_record(record):
    try:
        res = requests.post(GAS_URL, json=record, timeout=10)
        return res.status_code == 200
    except Exception as e:
        st.error(f"GAS通信エラー: {e}")
        return False

# CSV読み込み
try:
    df = pd.read_csv("questions.csv", encoding="utf-8-sig", header=None)
    df.columns = [
        "番号", "問題文",
        "選択肢1", "選択肢2", "選択肢3", "選択肢4", "選択肢5",
        "答え"
    ]
except Exception as e:
    st.error(f"CSV読込エラー: {e}")
    st.stop()

# session_state
defaults = {
    "username": None,
    "history": [],
    "total": 0,
    "correct_count": 0,
    "answered": False,
    "last_answer": None,
    "last_confidence": None,
    "question_set": None,
    "q_index": 0
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# 名前入力
if st.session_state.username is None:
    st.title("核医学5択アプリ")
    name = st.text_input("名前（ひらがな）")

    if st.button("開始"):
        name = name.strip()

        if name == "":
            st.error("名前を入力して")
        elif not re.fullmatch(r"[ぁ-んー]+", name):
            st.error("ひらがなのみで入力して")
        else:
            st.session_state.username = name
            st.rerun()

    st.stop()

# 問題セット
QUESTION_COUNT = min(20, len(df))

if st.session_state.question_set is None:
    idxs = list(range(len(df)))
    random.shuffle(idxs)
    st.session_state.question_set = idxs[:QUESTION_COUNT]
    st.session_state.q_index = 0

def next_q():
    st.session_state.q_index += 1
    st.session_state.answered = False
    st.session_state.last_answer = None
    st.session_state.last_confidence = None

# サイドバー
st.sidebar.header("スコア")
st.sidebar.write(f"名前：{st.session_state.username}")
st.sidebar.write(f"解答数：{st.session_state.total}")
st.sidebar.write(f"正解数：{st.session_state.correct_count}")

rate = 0 if st.session_state.total == 0 else st.session_state.correct_count / st.session_state.total * 100
st.sidebar.write(f"正答率：{rate:.1f}%")

st.sidebar.markdown("---")
st.sidebar.subheader("管理者")
admin_pw = st.sidebar.text_input("パスワード", type="password")

if admin_pw == "admin123":
    st.title("🔐 管理者ダッシュボード")
    st.subheader("問題一覧")
    st.dataframe(df)
    st.info("履歴はGoogleスプレッドシートで確認してください。")
    st.stop()

# 終了
if st.session_state.q_index >= len(st.session_state.question_set):
    total_q = len(st.session_state.question_set)

    st.title("お疲れ様でした！")
    st.write(f"正解数：{st.session_state.correct_count} / {total_q}")

    rate = st.session_state.correct_count / total_q * 100
    st.write(f"正答率：{rate:.1f}%")

    if st.button("もう一度"):
        st.session_state.username = None
        st.session_state.history = []
        st.session_state.total = 0
        st.session_state.correct_count = 0
        st.session_state.answered = False
        st.session_state.last_answer = None
        st.session_state.last_confidence = None
        st.session_state.question_set = None
        st.session_state.q_index = 0
        st.rerun()

    st.stop()

# 問題表示
idx = st.session_state.question_set[st.session_state.q_index]
q = df.iloc[idx]

st.subheader(f"{st.session_state.q_index + 1} / {len(st.session_state.question_set)}")
st.write(q["問題文"])

choices = [
    f"① {q['選択肢1']}",
    f"② {q['選択肢2']}",
    f"③ {q['選択肢3']}",
    f"④ {q['選択肢4']}",
    f"⑤ {q['選択肢5']}"
]

user_answer = st.radio("答え", choices, key=f"a_{idx}")

confidence = st.radio(
    "自信度",
    [1, 2, 3, 4, 5],
    horizontal=True,
    format_func=lambda x: {
        1: "1 全然ない",
        2: "2 ない",
        3: "3 普通",
        4: "4 ある",
        5: "5 めちゃある"
    }[x],
    key=f"c_{idx}"
)
# 答え合わせ
if not st.session_state.answered:
    if st.button("答え合わせ"):
        try:
            correct_num = int(float(q["答え"]))
        except:
            st.error(f"答え列が不正です: {q['答え']}")
            st.stop()

        if correct_num < 1 or correct_num > 5:
            st.error("答えは1〜5で入力してください")
            st.stop()

        correct_text = choices[correct_num - 1]
        is_correct = user_answer == correct_text

        st.session_state.total += 1

        if is_correct:
            st.session_state.correct_count += 1

        record = {
            "日時": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "名前": str(st.session_state.username),
            "番号": str(q["番号"]),
            "問題文": str(q["問題文"]),
            "自分の答え": str(user_answer),
            "正解": str(correct_text),
            "正誤": "正解" if is_correct else "不正解",
            "自信度": str(confidence)
        }

        st.session_state.history.append(record)

        ok = save_record(record)

        if not ok:
            st.error("スプレッドシート保存に失敗しました")
            st.stop()

        st.session_state.last_answer = user_answer
        st.session_state.last_confidence = confidence
        st.session_state.answered = True

        st.rerun()

# 結果表示
if st.session_state.answered:
    correct_num = int(float(q["答え"]))
    correct_text = choices[correct_num - 1]

    if st.session_state.last_answer == correct_text:
        st.success("正解！")
    else:
        st.error(f"不正解。正解は {correct_text}")

    st.write(f"自信度：{st.session_state.last_confidence}")

    if st.button("次へ"):
        next_q()
        st.rerun()

# 履歴
st.markdown("---")

with st.expander("履歴"):
    if st.session_state.history:
        st.dataframe(pd.DataFrame(st.session_state.history))
    else:
        st.write("なし")