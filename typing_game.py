"""タイピングゲーム - 全画面・ゲームロジック・データ管理"""
import os
import sys
import json
import time
import random
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QStackedWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QProgressBar, QMessageBox, QDialog, QLineEdit, QFormLayout,
    QDialogButtonBox, QAbstractItemView, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QKeyEvent

# ---------------------------------------------------------------------------
# データディレクトリ
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# ---------------------------------------------------------------------------
# デフォルト単語
# ---------------------------------------------------------------------------
DEFAULT_WORDS = [
    {"id": 1, "japanese": "さくら", "reading": "さくら"},
    {"id": 2, "japanese": "こんにちは", "reading": "こんにちは"},
    {"id": 3, "japanese": "ありがとう", "reading": "ありがとう"},
    {"id": 4, "japanese": "パソコン", "reading": "ぱそこん"},
    {"id": 5, "japanese": "プログラミング", "reading": "ぷろぐらみんぐ"},
    {"id": 6, "japanese": "タイピング", "reading": "たいぴんぐ"},
    {"id": 7, "japanese": "しんぶん", "reading": "しんぶん"},
    {"id": 8, "japanese": "がっこう", "reading": "がっこう"},
    {"id": 9, "japanese": "せんせい", "reading": "せんせい"},
    {"id": 10, "japanese": "でんわ", "reading": "でんわ"},
    {"id": 11, "japanese": "びょういん", "reading": "びょういん"},
    {"id": 12, "japanese": "ちゅうしゃじょう", "reading": "ちゅうしゃじょう"},
    {"id": 13, "japanese": "しゃしん", "reading": "しゃしん"},
    {"id": 14, "japanese": "きょうしつ", "reading": "きょうしつ"},
    {"id": 15, "japanese": "りょこう", "reading": "りょこう"},
    {"id": 16, "japanese": "にっぽん", "reading": "にっぽん"},
    {"id": 17, "japanese": "けっこん", "reading": "けっこん"},
    {"id": 18, "japanese": "おはようございます", "reading": "おはようございます"},
    {"id": 19, "japanese": "すみません", "reading": "すみません"},
    {"id": 20, "japanese": "インターネット", "reading": "いんたーねっと"},
    {"id": 21, "japanese": "コンピューター", "reading": "こんぴゅーたー"},
    {"id": 22, "japanese": "じてんしゃ", "reading": "じてんしゃ"},
    {"id": 23, "japanese": "ひこうき", "reading": "ひこうき"},
    {"id": 24, "japanese": "としょかん", "reading": "としょかん"},
    {"id": 25, "japanese": "だいがく", "reading": "だいがく"},
    {"id": 26, "japanese": "けいたいでんわ", "reading": "けいたいでんわ"},
    {"id": 27, "japanese": "しょくどう", "reading": "しょくどう"},
    {"id": 28, "japanese": "かいしゃ", "reading": "かいしゃ"},
    {"id": 29, "japanese": "にほんご", "reading": "にほんご"},
    {"id": 30, "japanese": "キーボード", "reading": "きーぼーど"},
]


# ===========================================================================
# DataManager
# ===========================================================================
class DataManager:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.words_path = os.path.join(DATA_DIR, "words.json")
        self.scores_path = os.path.join(DATA_DIR, "scores.json")

    # --- Words ---
    def load_words(self):
        if os.path.exists(self.words_path):
            with open(self.words_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # 旧フォーマット互換
                if isinstance(data, dict):
                    data = data.get("words", [])
                # インデックスから id を付与
                for i, w in enumerate(data):
                    w["id"] = i + 1
                return data
        # 初回: デフォルト単語を保存
        self.save_words(DEFAULT_WORDS)
        return [dict(w, id=i+1) for i, w in enumerate(DEFAULT_WORDS)]

    def save_words(self, words):
        data = []
        for w in words:
            entry = {"japanese": w["japanese"]}
            reading = w.get("reading", w["japanese"])
            if reading != w["japanese"]:
                entry["reading"] = reading
            data.append(entry)
        with open(self.words_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def next_word_id(self, words):
        return len(words) + 1

    # --- Scores ---
    def load_scores(self):
        if os.path.exists(self.scores_path):
            with open(self.scores_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("history", [])
        return []

    def save_score(self, record):
        history = self.load_scores()
        history.insert(0, record)
        with open(self.scores_path, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "history": history}, f, ensure_ascii=False, indent=2)

    def clear_scores(self):
        with open(self.scores_path, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "history": []}, f, ensure_ascii=False, indent=2)


# ===========================================================================
# RomajiEngine
# ===========================================================================
class RomajiEngine:
    """かな→ローマ字変換エンジン。複数入力パターン対応。"""

    BASIC_KANA = {
        "あ": ["a"], "い": ["i"], "う": ["u"], "え": ["e"], "お": ["o"],
        "か": ["ka"], "き": ["ki"], "く": ["ku"], "け": ["ke"], "こ": ["ko"],
        "さ": ["sa"], "し": ["si", "shi", "ci"], "す": ["su"], "せ": ["se"], "そ": ["so"],
        "た": ["ta"], "ち": ["ti", "chi"], "つ": ["tu", "tsu"], "て": ["te"], "と": ["to"],
        "な": ["na"], "に": ["ni"], "ぬ": ["nu"], "ね": ["ne"], "の": ["no"],
        "は": ["ha"], "ひ": ["hi"], "ふ": ["hu", "fu"], "へ": ["he"], "ほ": ["ho"],
        "ま": ["ma"], "み": ["mi"], "む": ["mu"], "め": ["me"], "も": ["mo"],
        "や": ["ya"], "ゆ": ["yu"], "よ": ["yo"],
        "ら": ["ra"], "り": ["ri"], "る": ["ru"], "れ": ["re"], "ろ": ["ro"],
        "わ": ["wa"], "を": ["wo"],
        "ん": ["nn", "n'", "xn"],
        # 濁音
        "が": ["ga"], "ぎ": ["gi"], "ぐ": ["gu"], "げ": ["ge"], "ご": ["go"],
        "ざ": ["za"], "じ": ["zi", "ji"], "ず": ["zu"], "ぜ": ["ze"], "ぞ": ["zo"],
        "だ": ["da"], "ぢ": ["di"], "づ": ["du", "dzu"], "で": ["de"], "ど": ["do"],
        "ば": ["ba"], "び": ["bi"], "ぶ": ["bu"], "べ": ["be"], "ぼ": ["bo"],
        "ぱ": ["pa"], "ぴ": ["pi"], "ぷ": ["pu"], "ぺ": ["pe"], "ぽ": ["po"],
        # 小文字
        "ぁ": ["xa", "la"], "ぃ": ["xi", "li"], "ぅ": ["xu", "lu"],
        "ぇ": ["xe", "le"], "ぉ": ["xo", "lo"],
        "ゃ": ["xya", "lya"], "ゅ": ["xyu", "lyu"], "ょ": ["xyo", "lyo"],
        "っ": ["xtu", "ltu", "xtsu", "ltsu"],
        # 長音
        "ー": ["-"],
    }

    COMBO_KANA = {
        "きゃ": ["kya"], "きゅ": ["kyu"], "きょ": ["kyo"],
        "しゃ": ["sha", "sya", "sixya", "shixya"], "しゅ": ["shu", "syu"], "しょ": ["sho", "syo"],
        "ちゃ": ["cha", "tya", "cya", "tixya"], "ちゅ": ["chu", "tyu", "cyu"], "ちょ": ["cho", "tyo", "cyo"],
        "にゃ": ["nya"], "にゅ": ["nyu"], "にょ": ["nyo"],
        "ひゃ": ["hya"], "ひゅ": ["hyu"], "ひょ": ["hyo"],
        "みゃ": ["mya"], "みゅ": ["myu"], "みょ": ["myo"],
        "りゃ": ["rya"], "りゅ": ["ryu"], "りょ": ["ryo"],
        "ぎゃ": ["gya"], "ぎゅ": ["gyu"], "ぎょ": ["gyo"],
        "じゃ": ["ja", "zya", "jya", "zixya"], "じゅ": ["ju", "zyu", "jyu"], "じょ": ["jo", "zyo", "jyo"],
        "ぢゃ": ["dya", "dixya"], "ぢゅ": ["dyu"], "ぢょ": ["dyo"],
        "びゃ": ["bya"], "びゅ": ["byu"], "びょ": ["byo"],
        "ぴゃ": ["pya"], "ぴゅ": ["pyu"], "ぴょ": ["pyo"],
    }

    # ん の後に母音/y/n が来る場合は "n" 単独不可
    _N_AMBIGUOUS_NEXT = set("aiueoyん")

    @staticmethod
    def _kata_to_hira(text):
        """カタカナをひらがなに変換"""
        result = []
        for ch in text:
            cp = ord(ch)
            if 0x30A1 <= cp <= 0x30F6:
                result.append(chr(cp - 0x60))
            elif ch == "ヴ":
                result.append("ゔ")
            else:
                result.append(ch)
        return "".join(result)

    def get_romaji_groups(self, japanese_text):
        """
        日本語テキストをローマ字グループのリストに変換。
        各グループは (かな文字列, [ローマ字候補リスト]) のタプル。
        """
        text = self._kata_to_hira(japanese_text)
        groups = []
        i = 0
        while i < len(text):
            # 促音 + 次のかな
            if text[i] == "っ" and i + 1 < len(text):
                next_unit, next_len = self._get_kana_unit(text, i + 1)
                if next_unit:
                    next_options = self._lookup(next_unit)
                    if next_options:
                        # 子音を2重化
                        doubled = []
                        for opt in next_options:
                            if opt and opt[0].isalpha():
                                doubled.append(opt[0] + opt)
                        # 単独っ + 次のかなを別々に入力するパターンも追加
                        standalone = []
                        for xtu in ["xtu", "ltu", "xtsu", "ltsu"]:
                            for opt in next_options:
                                standalone.append(xtu + opt)
                        all_options = doubled + standalone
                        if all_options:
                            groups.append(("っ" + next_unit, all_options))
                            i += 1 + next_len
                            continue

            # 拗音（2文字コンボ）
            if i + 1 < len(text) and text[i:i+2] in self.COMBO_KANA:
                combo = text[i:i+2]
                groups.append((combo, list(self.COMBO_KANA[combo])))
                i += 2
                continue

            # ん の特殊処理
            if text[i] == "ん":
                options = list(self.BASIC_KANA["ん"])  # ["nn", "n'", "xn"]
                # 次の文字が母音/y/n でなければ "n" 単独も可
                next_ch = text[i + 1] if i + 1 < len(text) else None
                if next_ch is None or next_ch not in self._N_AMBIGUOUS_NEXT:
                    options = ["n"] + options
                groups.append(("ん", options))
                i += 1
                continue

            # 基本かな
            if text[i] in self.BASIC_KANA:
                groups.append((text[i], list(self.BASIC_KANA[text[i]])))
                i += 1
                continue

            # それ以外（句読点・記号等）: そのまま
            groups.append((text[i], [text[i]]))
            i += 1

        return groups

    def _get_kana_unit(self, text, pos):
        """pos位置から始まるかな単位（拗音なら2文字、基本かなら1文字）を取得"""
        if pos + 1 < len(text) and text[pos:pos+2] in self.COMBO_KANA:
            return text[pos:pos+2], 2
        if pos < len(text) and text[pos] in self.BASIC_KANA:
            return text[pos], 1
        return None, 0

    def _lookup(self, kana_unit):
        """かな単位のローマ字候補を返す"""
        if kana_unit in self.COMBO_KANA:
            return list(self.COMBO_KANA[kana_unit])
        if kana_unit in self.BASIC_KANA:
            return list(self.BASIC_KANA[kana_unit])
        return None

    def get_display_romaji(self, japanese_text):
        """表示用のローマ字（各グループの最初の候補を連結）"""
        groups = self.get_romaji_groups(japanese_text)
        return "".join(opts[0] for _, opts in groups)


# ===========================================================================
# InputState
# ===========================================================================
class InputState:
    """1単語分の入力状態を管理"""

    def __init__(self, romaji_groups):
        """
        romaji_groups: [(kana, [romaji_options]), ...]
        """
        self.romaji_groups = romaji_groups
        self.current_group_index = 0
        self.current_input = ""
        self.valid_options = list(romaji_groups[0][1]) if romaji_groups else []
        self.total_correct = 0
        self.total_miss = 0
        self.miss_keys = {}
        self._completed_romaji = []  # 各グループの確定ローマ字

    def is_word_complete(self):
        return self.current_group_index >= len(self.romaji_groups)

    def process_key(self, key):
        """
        キー入力を処理。
        戻り値: (is_valid, is_group_complete, is_word_complete)
        """
        if self.is_word_complete():
            return False, False, True

        candidate = self.current_input + key

        # 候補をフィルタ
        matching = [opt for opt in self.valid_options if opt.startswith(candidate)]

        if not matching:
            # ん の "n" 曖昧性解決: 現在 "n" が候補にあり完全一致で、
            # 次のキーが新しいグループの先頭として有効な場合
            if self.current_input == "n" and "n" in self.valid_options:
                # "n" で確定して次のグループへ進む
                self._complete_group("n")
                if self.is_word_complete():
                    # ミスとして処理
                    self.total_miss += 1
                    self.miss_keys[key] = self.miss_keys.get(key, 0) + 1
                    return False, False, True
                # 新しいグループで再度このキーを処理
                return self.process_key(key)

            # ミス
            self.total_miss += 1
            self.miss_keys[key] = self.miss_keys.get(key, 0) + 1
            return False, False, False

        self.current_input = candidate
        self.valid_options = matching
        self.total_correct += 1

        # 完全一致がある場合
        exact = [opt for opt in matching if opt == candidate]
        if exact:
            if len(matching) == 1:
                # 唯一の完全一致: グループ完了
                self._complete_group(candidate)
                return True, True, self.is_word_complete()
            else:
                # 完全一致だが他の候補もある（例: "n" と "nn"）
                # まだ確定しない、次のキーで判断
                return True, False, False

        return True, False, False

    def _complete_group(self, romaji):
        """現在のグループを確定して次へ"""
        self._completed_romaji.append(romaji)
        self.current_group_index += 1
        self.current_input = ""
        if not self.is_word_complete():
            self.valid_options = list(self.romaji_groups[self.current_group_index][1])
        else:
            self.valid_options = []

    def get_display_info(self):
        """表示用情報を返す"""
        completed = "".join(self._completed_romaji)
        current_partial = self.current_input

        # 現在グループの表示用ローマ字（最初の候補）
        if not self.is_word_complete():
            current_display = self.romaji_groups[self.current_group_index][1][0]
        else:
            current_display = ""

        # 未入力グループの表示用ローマ字
        remaining_groups = ""
        for i in range(self.current_group_index + 1, len(self.romaji_groups)):
            remaining_groups += self.romaji_groups[i][1][0]

        return {
            "completed": completed,
            "current_partial": current_partial,
            "current_display": current_display,
            "remaining": remaining_groups,
        }


# ===========================================================================
# TitleScreen
# ===========================================================================
class TitleScreen(QWidget):
    start_game = pyqtSignal()
    open_registration = pyqtSignal()
    open_history = pyqtSignal()
    exit_app = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)

        # タイトル
        title = QLabel("タイピングゲーム")
        title.setFont(QFont("Meiryo UI", 36, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #e94560; margin-bottom: 20px;")
        layout.addWidget(title)

        subtitle = QLabel("日本語ローマ字タイピング練習")
        subtitle.setFont(QFont("Meiryo UI", 14))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #aaaaaa;")
        layout.addWidget(subtitle)

        layout.addSpacing(30)

        # ボタン
        btn_style = "min-width: 280px; font-size: 18px; padding: 14px;"
        for text, signal in [
            ("ゲーム開始", self.start_game),
            ("単語登録", self.open_registration),
            ("スコア履歴", self.open_history),
            ("終了", self.exit_app),
        ]:
            btn = QPushButton(text)
            btn.setStyleSheet(btn_style)
            btn.clicked.connect(signal.emit)
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn, alignment=Qt.AlignCenter)


# ===========================================================================
# GameScreen
# ===========================================================================
class GameScreen(QWidget):
    game_over = pyqtSignal(dict)

    def __init__(self, data_manager, romaji_engine, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.romaji_engine = romaji_engine
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

        self.time_remaining_ms = 0
        self.max_time_ms = 0
        self.current_word = None
        self.input_state = None
        self.words = []
        self.word_queue = []
        self.stats = {}
        self._running = False

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # 上部: スコア・WPM・正解率
        top_bar = QHBoxLayout()
        self.lbl_score = QLabel("スコア: 0")
        self.lbl_score.setFont(QFont("Meiryo UI", 12, QFont.Bold))
        self.lbl_score.setStyleSheet("color: #e94560;")
        top_bar.addWidget(self.lbl_score)

        self.lbl_wpm = QLabel("WPM: 0")
        self.lbl_wpm.setFont(QFont("Meiryo UI", 12))
        self.lbl_wpm.setStyleSheet("color: #00ff88;")
        top_bar.addWidget(self.lbl_wpm)

        self.lbl_accuracy = QLabel("正解率: 100%")
        self.lbl_accuracy.setFont(QFont("Meiryo UI", 12))
        self.lbl_accuracy.setStyleSheet("color: #88ccff;")
        top_bar.addWidget(self.lbl_accuracy)

        self.lbl_words = QLabel("単語: 0")
        self.lbl_words.setFont(QFont("Meiryo UI", 12))
        self.lbl_words.setStyleSheet("color: #aaaaaa;")
        top_bar.addWidget(self.lbl_words)

        top_bar.addStretch()
        layout.addLayout(top_bar)

        # タイマーバー
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(1000)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(20)
        layout.addWidget(self.progress_bar)

        self.lbl_time = QLabel("0.0秒")
        self.lbl_time.setFont(QFont("Meiryo UI", 14, QFont.Bold))
        self.lbl_time.setAlignment(Qt.AlignCenter)
        self.lbl_time.setStyleSheet("color: #00ff88;")
        layout.addWidget(self.lbl_time)

        layout.addStretch()

        # 日本語表示
        self.lbl_japanese = QLabel("")
        self.lbl_japanese.setFont(QFont("Meiryo UI", 48, QFont.Bold))
        self.lbl_japanese.setAlignment(Qt.AlignCenter)
        self.lbl_japanese.setStyleSheet("color: #ffffff; margin: 20px;")
        layout.addWidget(self.lbl_japanese)

        # ローマ字表示
        self.lbl_romaji = QLabel("")
        self.lbl_romaji.setFont(QFont("Consolas", 32))
        self.lbl_romaji.setAlignment(Qt.AlignCenter)
        self.lbl_romaji.setTextFormat(Qt.RichText)
        layout.addWidget(self.lbl_romaji)

        layout.addStretch()

        # ミス表示
        self.lbl_miss_flash = QLabel("")
        self.lbl_miss_flash.setFont(QFont("Meiryo UI", 16))
        self.lbl_miss_flash.setAlignment(Qt.AlignCenter)
        self.lbl_miss_flash.setStyleSheet("color: #e94560;")
        layout.addWidget(self.lbl_miss_flash)

        layout.addStretch()

        # Escで戻るヒント
        hint = QLabel("Escキーでタイトルに戻る")
        hint.setFont(QFont("Meiryo UI", 9))
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: #555555;")
        layout.addWidget(hint)

    def start_game(self):
        self.words = self.data_manager.load_words()
        if not self.words:
            QMessageBox.warning(self, "単語なし", "単語が登録されていません。\n先に単語登録を行ってください。")
            return False

        self.word_queue = list(self.words)
        random.shuffle(self.word_queue)
        self.time_remaining_ms = 0
        self.max_time_ms = 0
        self.stats = {
            "total_correct": 0,
            "total_miss": 0,
            "miss_keys": {},
            "words_completed": 0,
            "start_time": time.time(),
        }
        self._running = True
        self.lbl_miss_flash.setText("")
        self._load_next_word()
        self.timer.start(100)
        self.setFocus()
        return True

    def stop_game(self):
        self._running = False
        self.timer.stop()

    def _pick_word(self):
        if not self.word_queue:
            self.word_queue = list(self.words)
            random.shuffle(self.word_queue)
        return self.word_queue.pop()

    def _load_next_word(self):
        word = self._pick_word()
        self.current_word = word
        reading = word.get("reading", word["japanese"])
        groups = self.romaji_engine.get_romaji_groups(reading)
        self.input_state = InputState(groups)

        display_romaji = self.romaji_engine.get_display_romaji(reading)
        added_time_ms = len(display_romaji) * 1000  # 1文字1秒
        self.time_remaining_ms += added_time_ms
        self.max_time_ms = self.time_remaining_ms

        self.lbl_japanese.setText(word["japanese"])
        self._update_romaji_display()
        self._update_stats_display()

    def _tick(self):
        self.time_remaining_ms -= 100
        if self.time_remaining_ms <= 0:
            self.time_remaining_ms = 0
            self.timer.stop()
            self._running = False
            self._game_over()
            return
        self._update_timer_display()

    def _update_timer_display(self):
        secs = self.time_remaining_ms / 1000.0
        self.lbl_time.setText(f"{secs:.1f}秒")

        ratio = self.time_remaining_ms / max(self.max_time_ms, 1)
        self.progress_bar.setValue(int(ratio * 1000))

        # 色変化
        if ratio > 0.5:
            color = "#00ff88"
        elif ratio > 0.25:
            color = "#ffcc00"
        else:
            color = "#e94560"
        self.progress_bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}")
        self.lbl_time.setStyleSheet(f"color: {color};")

    def _update_romaji_display(self):
        if self.input_state is None or self.input_state.is_word_complete():
            return
        info = self.input_state.get_display_info()
        html = (
            f'<span style="color:#00ff88;">{info["completed"]}</span>'
            f'<span style="color:#00ff88;">{info["current_partial"]}</span>'
        )
        remaining_in_current = info["current_display"][len(info["current_partial"]):]
        if remaining_in_current:
            html += f'<span style="color:#ffff00; text-decoration:underline;">{remaining_in_current[0]}</span>'
            if len(remaining_in_current) > 1:
                html += f'<span style="color:#aaaaaa;">{remaining_in_current[1:]}</span>'
        html += f'<span style="color:#aaaaaa;">{info["remaining"]}</span>'
        self.lbl_romaji.setText(html)

    def _update_stats_display(self):
        s = self.stats
        total = s["total_correct"] + s["total_miss"]
        accuracy = (s["total_correct"] / total * 100) if total > 0 else 100.0
        elapsed = time.time() - s["start_time"]
        minutes = elapsed / 60.0
        wpm = (s["total_correct"] / 5.0) / minutes if minutes > 0.01 else 0

        base_score = s["words_completed"] * 100 + s["total_correct"] * 10
        penalty = s["total_miss"] * 5
        score = int((base_score - penalty) * (accuracy / 100.0))
        score = max(0, score)

        self.lbl_score.setText(f"スコア: {score}")
        self.lbl_wpm.setText(f"WPM: {wpm:.0f}")
        self.lbl_accuracy.setText(f"正解率: {accuracy:.0f}%")
        self.lbl_words.setText(f"単語: {s['words_completed']}")

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Escape:
            self.stop_game()
            self.game_over.emit({})  # 空dictはキャンセル扱い
            return

        if not self._running or self.input_state is None:
            return
        if event.isAutoRepeat():
            return

        key = event.text().lower()
        if not key or key not in "abcdefghijklmnopqrstuvwxyz-'":
            return

        is_valid, is_group_complete, is_word_complete = self.input_state.process_key(key)

        if is_valid:
            self.stats["total_correct"] = self.input_state.total_correct
            self._update_romaji_display()
            self.lbl_miss_flash.setText("")

            if is_word_complete:
                self.stats["words_completed"] += 1
                # ミスキー統合
                for k, v in self.input_state.miss_keys.items():
                    self.stats["miss_keys"][k] = self.stats["miss_keys"].get(k, 0) + v
                self.stats["total_miss"] = self.input_state.total_miss + sum(
                    s.get("total_miss", 0) for s in [self.stats] if False)
                # 累積ミス再計算
                self.stats["total_miss"] = sum(self.stats["miss_keys"].values())
                self._load_next_word()
        else:
            self.stats["total_miss"] = self.input_state.total_miss
            for k, v in self.input_state.miss_keys.items():
                self.stats["miss_keys"][k] = self.stats["miss_keys"].get(k, 0) + v
            # ミス再計算（重複防止のため miss_keys の合計を使う）
            self.stats["total_miss"] = sum(self.stats["miss_keys"].values())
            self.lbl_miss_flash.setText(f"✗ '{key}'")
            # 短時間後にクリア
            QTimer.singleShot(500, lambda: self.lbl_miss_flash.setText("")
                              if self.lbl_miss_flash.text() == f"✗ '{key}'" else None)

        self._update_stats_display()

    def _game_over(self):
        elapsed = time.time() - self.stats["start_time"]
        total_correct = self.stats["total_correct"]
        total_miss = self.stats["total_miss"]
        total = total_correct + total_miss
        accuracy = (total_correct / total * 100) if total > 0 else 100.0
        minutes = elapsed / 60.0
        wpm = (total_correct / 5.0) / minutes if minutes > 0.01 else 0

        base_score = self.stats["words_completed"] * 100 + total_correct * 10
        penalty = total_miss * 5
        score = int((base_score - penalty) * (accuracy / 100.0))
        score = max(0, score)

        miss_keys = self.stats["miss_keys"]
        top5 = sorted(miss_keys.items(), key=lambda x: x[1], reverse=True)[:5]

        result = {
            "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "wpm": round(wpm, 1),
            "accuracy": round(accuracy, 1),
            "total_correct": total_correct,
            "total_miss": total_miss,
            "words_completed": self.stats["words_completed"],
            "score": score,
            "top5_miss_keys": top5,
            "elapsed_seconds": round(elapsed, 1),
        }
        self.data_manager.save_score(result)
        self.game_over.emit(result)


# ===========================================================================
# ResultScreen
# ===========================================================================
class ResultScreen(QWidget):
    back_to_title = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(15)

        header = QLabel("ゲーム終了!")
        header.setFont(QFont("Meiryo UI", 32, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("color: #e94560;")
        layout.addWidget(header)

        layout.addSpacing(10)

        # 結果ラベル
        self.lbl_score = QLabel()
        self.lbl_score.setFont(QFont("Meiryo UI", 28, QFont.Bold))
        self.lbl_score.setAlignment(Qt.AlignCenter)
        self.lbl_score.setStyleSheet("color: #ffcc00;")
        layout.addWidget(self.lbl_score)

        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(40)

        self.stat_labels = {}
        for key, name, color in [
            ("wpm", "WPM", "#00ff88"),
            ("accuracy", "正解率", "#88ccff"),
            ("words", "完了単語", "#ffffff"),
            ("miss", "ミス数", "#e94560"),
            ("time", "経過時間", "#aaaaaa"),
        ]:
            container = QVBoxLayout()
            name_lbl = QLabel(name)
            name_lbl.setFont(QFont("Meiryo UI", 10))
            name_lbl.setAlignment(Qt.AlignCenter)
            name_lbl.setStyleSheet("color: #888888;")
            container.addWidget(name_lbl)

            val_lbl = QLabel("-")
            val_lbl.setFont(QFont("Meiryo UI", 20, QFont.Bold))
            val_lbl.setAlignment(Qt.AlignCenter)
            val_lbl.setStyleSheet(f"color: {color};")
            container.addWidget(val_lbl)

            self.stat_labels[key] = val_lbl
            stats_layout.addLayout(container)

        layout.addLayout(stats_layout)

        layout.addSpacing(20)

        # ミスタイプTOP5
        miss_header = QLabel("ミスタイプ TOP5")
        miss_header.setFont(QFont("Meiryo UI", 14, QFont.Bold))
        miss_header.setAlignment(Qt.AlignCenter)
        miss_header.setStyleSheet("color: #e94560;")
        layout.addWidget(miss_header)

        self.lbl_miss_top5 = QLabel("")
        self.lbl_miss_top5.setFont(QFont("Consolas", 16))
        self.lbl_miss_top5.setAlignment(Qt.AlignCenter)
        self.lbl_miss_top5.setTextFormat(Qt.RichText)
        layout.addWidget(self.lbl_miss_top5)

        layout.addSpacing(30)

        btn = QPushButton("タイトルに戻る")
        btn.setStyleSheet("min-width: 200px; font-size: 16px;")
        btn.clicked.connect(self.back_to_title.emit)
        btn.setCursor(Qt.PointingHandCursor)
        layout.addWidget(btn, alignment=Qt.AlignCenter)

    def show_results(self, stats):
        if not stats:
            return
        self.lbl_score.setText(f"スコア: {stats.get('score', 0)}")
        self.stat_labels["wpm"].setText(f"{stats.get('wpm', 0)}")
        self.stat_labels["accuracy"].setText(f"{stats.get('accuracy', 0)}%")
        self.stat_labels["words"].setText(f"{stats.get('words_completed', 0)}")
        self.stat_labels["miss"].setText(f"{stats.get('total_miss', 0)}")
        self.stat_labels["time"].setText(f"{stats.get('elapsed_seconds', 0)}秒")

        top5 = stats.get("top5_miss_keys", [])
        if top5:
            parts = []
            for key, count in top5:
                parts.append(f'<span style="color:#e94560; font-weight:bold;">"{key}"</span>'
                             f'<span style="color:#aaaaaa;"> × {count}</span>')
            self.lbl_miss_top5.setText("  |  ".join(parts))
        else:
            self.lbl_miss_top5.setText('<span style="color:#00ff88;">ミスなし!</span>')


# ===========================================================================
# WordRegistrationScreen
# ===========================================================================
class WordRegistrationScreen(QWidget):
    back_to_title = pyqtSignal()

    def __init__(self, data_manager, romaji_engine, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.romaji_engine = romaji_engine
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("単語登録")
        header.setFont(QFont("Meiryo UI", 24, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("color: #e94560;")
        layout.addWidget(header)

        # テーブル
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "日本語", "ローマ字", "操作"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        # ボタン
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("単語を追加")
        btn_add.clicked.connect(self._add_word)
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_layout.addWidget(btn_add)

        btn_back = QPushButton("戻る")
        btn_back.clicked.connect(self.back_to_title.emit)
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_layout.addWidget(btn_back)

        layout.addLayout(btn_layout)

    def refresh_table(self):
        words = self.data_manager.load_words()
        self.table.setRowCount(len(words))
        for row, word in enumerate(words):
            self.table.setItem(row, 0, QTableWidgetItem(str(word.get("id", ""))))
            self.table.setItem(row, 1, QTableWidgetItem(word.get("japanese", "")))
            reading = word.get("reading", word.get("japanese", ""))
            romaji = self.romaji_engine.get_display_romaji(reading)
            self.table.setItem(row, 2, QTableWidgetItem(romaji))

            # 操作ボタン
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            btn_layout.setSpacing(4)

            btn_edit = QPushButton("編集")
            btn_edit.setStyleSheet("padding: 4px 8px; font-size: 12px;")
            btn_edit.setCursor(Qt.PointingHandCursor)
            word_id = word.get("id")
            btn_edit.clicked.connect(lambda _, wid=word_id: self._edit_word(wid))
            btn_layout.addWidget(btn_edit)

            btn_del = QPushButton("削除")
            btn_del.setStyleSheet("padding: 4px 8px; font-size: 12px; color: #e94560;")
            btn_del.setCursor(Qt.PointingHandCursor)
            btn_del.clicked.connect(lambda _, wid=word_id: self._delete_word(wid))
            btn_layout.addWidget(btn_del)

            self.table.setCellWidget(row, 3, btn_widget)

    def _add_word(self):
        dialog = WordEditDialog(self, title="単語を追加")
        if dialog.exec_() == QDialog.Accepted:
            japanese, reading = dialog.get_values()
            if not japanese:
                return
            if not reading:
                reading = japanese
            words = self.data_manager.load_words()
            new_id = self.data_manager.next_word_id(words)
            words.append({"id": new_id, "japanese": japanese, "reading": reading})
            self.data_manager.save_words(words)
            self.refresh_table()

    def _edit_word(self, word_id):
        words = self.data_manager.load_words()
        word = next((w for w in words if w.get("id") == word_id), None)
        if not word:
            return
        dialog = WordEditDialog(self, title="単語を編集",
                                japanese=word.get("japanese", ""),
                                reading=word.get("reading", ""))
        if dialog.exec_() == QDialog.Accepted:
            japanese, reading = dialog.get_values()
            if not japanese:
                return
            if not reading:
                reading = japanese
            word["japanese"] = japanese
            word["reading"] = reading
            self.data_manager.save_words(words)
            self.refresh_table()

    def _delete_word(self, word_id):
        reply = QMessageBox.question(self, "確認", "この単語を削除しますか？",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            words = self.data_manager.load_words()
            words = [w for w in words if w.get("id") != word_id]
            self.data_manager.save_words(words)
            self.refresh_table()


class WordEditDialog(QDialog):
    def __init__(self, parent=None, title="", japanese="", reading=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        self.setStyleSheet("QDialog { background-color: #1a1a2e; }")

        layout = QFormLayout(self)

        self.edit_japanese = QLineEdit(japanese)
        self.edit_japanese.setPlaceholderText("例: さくら、プログラミング")
        layout.addRow("日本語:", self.edit_japanese)

        self.edit_reading = QLineEdit(reading)
        self.edit_reading.setPlaceholderText("例: さくら、ぷろぐらみんぐ (空欄なら日本語と同じ)")
        layout.addRow("読み(ひらがな):", self.edit_reading)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self):
        return self.edit_japanese.text().strip(), self.edit_reading.text().strip()


# ===========================================================================
# ScoreHistoryScreen
# ===========================================================================
class ScoreHistoryScreen(QWidget):
    back_to_title = pyqtSignal()

    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("スコア履歴")
        header.setFont(QFont("Meiryo UI", 24, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("color: #e94560;")
        layout.addWidget(header)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["日時", "スコア", "WPM", "正解率", "ミス数", "単語数"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        btn_clear = QPushButton("履歴クリア")
        btn_clear.clicked.connect(self._clear_history)
        btn_clear.setCursor(Qt.PointingHandCursor)
        btn_clear.setStyleSheet("color: #e94560;")
        btn_layout.addWidget(btn_clear)

        btn_back = QPushButton("戻る")
        btn_back.clicked.connect(self.back_to_title.emit)
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_layout.addWidget(btn_back)

        layout.addLayout(btn_layout)

    def refresh_table(self):
        history = self.data_manager.load_scores()
        self.table.setRowCount(len(history))
        for row, record in enumerate(history):
            self.table.setItem(row, 0, QTableWidgetItem(record.get("datetime", "")))
            self.table.setItem(row, 1, QTableWidgetItem(str(record.get("score", 0))))
            self.table.setItem(row, 2, QTableWidgetItem(str(record.get("wpm", 0))))
            self.table.setItem(row, 3, QTableWidgetItem(f"{record.get('accuracy', 0)}%"))
            self.table.setItem(row, 4, QTableWidgetItem(str(record.get("total_miss", 0))))
            self.table.setItem(row, 5, QTableWidgetItem(str(record.get("words_completed", 0))))

    def _clear_history(self):
        reply = QMessageBox.question(self, "確認", "スコア履歴をすべて削除しますか？",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.data_manager.clear_scores()
            self.refresh_table()


# ===========================================================================
# MainWindow
# ===========================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("タイピングゲーム")
        self.setMinimumSize(900, 600)
        self.resize(1000, 700)

        self.data_manager = DataManager()
        self.romaji_engine = RomajiEngine()

        self.stacked = QStackedWidget()
        self.setCentralWidget(self.stacked)

        # 画面生成
        self.title_screen = TitleScreen()
        self.game_screen = GameScreen(self.data_manager, self.romaji_engine)
        self.result_screen = ResultScreen()
        self.word_reg_screen = WordRegistrationScreen(self.data_manager, self.romaji_engine)
        self.score_screen = ScoreHistoryScreen(self.data_manager)

        self.stacked.addWidget(self.title_screen)
        self.stacked.addWidget(self.game_screen)
        self.stacked.addWidget(self.result_screen)
        self.stacked.addWidget(self.word_reg_screen)
        self.stacked.addWidget(self.score_screen)

        # シグナル接続
        self.title_screen.start_game.connect(self._on_start_game)
        self.title_screen.open_registration.connect(self._on_open_registration)
        self.title_screen.open_history.connect(self._on_open_history)
        self.title_screen.exit_app.connect(self.close)

        self.game_screen.game_over.connect(self._on_game_over)

        self.result_screen.back_to_title.connect(self._on_back_to_title)
        self.word_reg_screen.back_to_title.connect(self._on_back_to_title)
        self.score_screen.back_to_title.connect(self._on_back_to_title)

    def _on_start_game(self):
        if self.game_screen.start_game():
            self.stacked.setCurrentWidget(self.game_screen)

    def _on_game_over(self, stats):
        if stats:  # 通常のゲームオーバー
            self.result_screen.show_results(stats)
            self.stacked.setCurrentWidget(self.result_screen)
        else:  # Escキャンセル
            self.stacked.setCurrentWidget(self.title_screen)

    def _on_open_registration(self):
        self.word_reg_screen.refresh_table()
        self.stacked.setCurrentWidget(self.word_reg_screen)

    def _on_open_history(self):
        self.score_screen.refresh_table()
        self.stacked.setCurrentWidget(self.score_screen)

    def _on_back_to_title(self):
        self.stacked.setCurrentWidget(self.title_screen)
