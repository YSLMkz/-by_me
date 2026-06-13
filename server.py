"""
Сервер управления схватом.

Состояние схвата (угол, захвачено или нет) хранится ЗДЕСЬ, на сервере,
а не в браузере. Кнопки на странице шлют запросы сюда, сервер их
обрабатывает, меняет состояние и возвращает его обратно. Поэтому, если
открыть панель в двух вкладках, обе увидят одно и то же состояние —
оно общее, серверное.

Запуск:
    pip install flask
    python server.py
Затем открыть в браузере http://127.0.0.1:5000
"""

from flask import Flask, jsonify, request, send_from_directory
import os

app = Flask(__name__)

# ── Параметры механизма ──
ANGLE_OPEN = 0       # угол сервопривода в раскрытом положении
ANGLE_CLOSED = 67    # угол в зажатом положении
GAP_OPEN = 90        # раскрытие губок, мм
GAP_CLOSED = 62      # сжатие губок, мм

# ── Состояние схвата живёт на сервере ──
state = {
    "angle": ANGLE_OPEN,   # текущий угол сервопривода
    "gripping": False,     # зажата ли бутылка
    "force": 0,            # усилие на губке, Н (имитация датчика)
}


def angle_to_gap(angle):
    """Перевести угол сервопривода в раскрытие губок (мм)."""
    t = (angle - ANGLE_OPEN) / (ANGLE_CLOSED - ANGLE_OPEN)
    return round(GAP_OPEN + t * (GAP_CLOSED - GAP_OPEN))


def make_status():
    """Собрать текущий статус для отправки клиенту."""
    return {
        "angle": state["angle"],
        "gap": angle_to_gap(state["angle"]),
        "gripping": state["gripping"],
        "force": state["force"],
        "state": (
            "раскрыт" if state["angle"] <= 5
            else ("захват" if state["gripping"] else "движение")
        ),
    }


# ── Раздача страницы ──
@app.route("/")
def index():
    return send_from_directory(os.path.dirname(__file__), "index.html")


# ── Команды управления (обрабатываются на сервере) ──
@app.route("/grip", methods=["POST", "GET"])
def grip():
    """Команда захвата: сервер выставляет закрытое положение."""
    state["angle"] = ANGLE_CLOSED
    state["gripping"] = True
    state["force"] = 16          # имитация показаний датчика силы
    return jsonify(make_status())


@app.route("/release", methods=["POST", "GET"])
def release():
    """Команда отпускания: сервер выставляет раскрытое положение."""
    state["angle"] = ANGLE_OPEN
    state["gripping"] = False
    state["force"] = 0
    return jsonify(make_status())


@app.route("/servo", methods=["POST", "GET"])
def servo():
    """Ручная установка угла сервопривода."""
    try:
        angle = int(request.args.get("angle", state["angle"]))
    except (TypeError, ValueError):
        return jsonify({"error": "bad angle"}), 400
    # ограничиваем угол рабочим диапазоном
    angle = max(ANGLE_OPEN, min(ANGLE_CLOSED, angle))
    state["angle"] = angle
    state["gripping"] = angle >= ANGLE_CLOSED - 5
    state["force"] = 16 if state["gripping"] else 0
    return jsonify(make_status())


@app.route("/status")
def status():
    """Отдать текущее состояние (панель опрашивает его автоматически)."""
    return jsonify(make_status())


if __name__ == "__main__":
    # host=0.0.0.0 — чтобы можно было открыть и с другого устройства в сети
    app.run(host="0.0.0.0", port=5000, debug=False)
