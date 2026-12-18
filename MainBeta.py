from playsound3 import playsound
from pymavlink import mavutil
from batfilestart import start_bat_file
import re

from PyQt6 import uic
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QObject, pyqtSignal
import time
import threading

# Запуск MavProxy
bat_thread = threading.Thread(target=start_bat_file, daemon=True)
bat_thread.start()

Form, Window = uic.loadUiType("dialog.ui")

app = QApplication([])

window = Window()
form = Form()
form.setupUi(window)
window.show()


# Класс сигналов для безопасного обновления UI из фоновых потоков
class GuiSignals(QObject):
    color_signal = pyqtSignal(int, str, bool)  # (номер_кнопки, цвет, это_голова)
    update_labels_signal = pyqtSignal()


signals = GuiSignals()


def apply_button_color(number_of_button: int, color: str, is_head: bool):
    buttons = {
        1: form.pushButtonHead1 if is_head else form.pushButton1,
        2: form.pushButtonHead2 if is_head else form.pushButton2,
        3: form.pushButtonHead3 if is_head else form.pushButton3,
        4: form.pushButtonHead4 if is_head else form.pushButton4,
    }
    btn = buttons.get(number_of_button)
    if btn:
        btn.setStyleSheet(f"background-color: {color};")
        btn.repaint()  # Принудительная немедленная перерисовка


def apply_labels_text():
    form.label1.setText(str(tar1 - tarreset1))
    form.label2.setText(str(tar2 - tarreset2))
    form.label3.setText(str(tar3 - tarreset3))
    form.label4.setText(str(tar4 - tarreset4))


# Привязка сигналов к функциям главного потока
signals.color_signal.connect(apply_button_color)
signals.update_labels_signal.connect(apply_labels_text)


def play_sound_async():
    threading.Thread(target=playsound, args=("bung.mp3",), daemon=True).start()


def do_connect(connect):
    vehicle = mavutil.mavlink_connection(connect)
    vehicle.wait_heartbeat()
    return vehicle


master = do_connect('udp:127.0.0.1:14551')

tar1 = tar2 = tar3 = tar4 = 0
tarreset1 = tarreset2 = tarreset3 = tarreset4 = 0
start_time1 = start_time2 = start_time3 = start_time4 = time.time()


def accept():
    print("ACCEPTED")


def rejected():
    print("REJECTED")


def set_new_text_label():
    signals.update_labels_signal.emit()


def set_mode(number_of_target, mode_num):
    master.mav.command_long_send(
        number_of_target,
        master.target_component,
        mavutil.mavlink.MAV_CMD_DO_SET_MODE,
        0, 1, mode_num, 0, 0, 0, 0, 0
    )


def change_color_red(number_of_button: int):
    signals.color_signal.emit(number_of_button, "red", False)
    play_sound_async()


def change_color_red_head(number_of_button: int):
    signals.color_signal.emit(number_of_button, "red", True)
    play_sound_async()


def change_color_green(number_of_button: int):
    signals.color_signal.emit(number_of_button, "green", False)


def change_color_green_head(number_of_button: int):
    signals.color_signal.emit(number_of_button, "green", True)


def relay_trigger(number_of_target: int):
    print("TRIGGER")
    change_color_green(number_of_target)
    change_color_green_head(number_of_target)

    master.mav.command_long_send(
        number_of_target,
        master.target_component,
        mavutil.mavlink.MAV_CMD_DO_SET_RELAY,
        0,  # confirmation
        0,  # param1 (Номер реле)
        1,  # param2 (1 - ON)
        0, 0, 0, 0, 0
    )

    time.sleep(0.5)

    master.mav.command_long_send(
        number_of_target,
        master.target_component,
        mavutil.mavlink.MAV_CMD_DO_SET_RELAY,
        0,  # confirmation
        0,  # param1 (Номер реле)
        0,  # param2 (0 - OFF)
        0, 0, 0, 0, 0
    )

    time.sleep(0.5)

    modes = form.comboBoxModes.currentText()
    print(modes)
    mn = 0
    match modes:
        case "Manual":
            mn = 0
        case "Auto":
            mn = 10
        case "Hold":
            mn = 4
        case "Circle":
            mn = 7
    # перевод в режим MANUAL/AUTO (0- manual, 10 - auto, 4 - Hold, 7- Circle)
    set_mode(number_of_target, mn)


def trigger_async(number_of_target: int):
    """Запускает relay_trigger в фоне при ручном нажатии кнопки, чтобы не блокировать UI"""
    threading.Thread(target=relay_trigger, args=(number_of_target,), daemon=True).start()


def get_telemetry():
    global tar1, tar2, tar3, tar4, start_time1, start_time2, start_time3, start_time4
    while True:
        try:
            msg = master.recv_match(blocking=True, timeout=1)
            if msg is not None:
                if msg.get_type() in ['STATUSTEXT']:
                    message = msg.to_dict()
                    mavtext = message['text']
                    print(f"Сообщение={mavtext}")

                    match mavtext:
                        case 'SHM1':
                            if time.time() - start_time1 > 4:
                                print("Мишень №1 поражена")
                                start_time1 = time.time()

                        case 'SHM2':
                            if time.time() - start_time2 > 1:
                                print("Мишень №2 поражена")
                                start_time2 = time.time()

                        case 'SHM3':
                            if time.time() - start_time3 > 4:
                                print("Мишень №3 поражена")
                                start_time3 = time.time()

                        case 'SHM4':
                            if time.time() - start_time4 > 4:
                                print("Мишень №4 поражена")
                                start_time4 = time.time()
                               

                        case _:
                            print("Что это было?")

                    # Парсим данные от мишени 1-55-1
                    res = re.findall(r'\d{1}-\d+-\d{1}', mavtext)
                    if res:
                        print("mavtext=", res[-1])
                        reslast = res[-1]
                        result = ''.join([str(x) for x in reslast])
                        target_num, num_tar, zona = result.split("-")
                        target_num = str(msg.get_srcSystem())  # Данные о номере мишени из ID
                        print("Данные", target_num, num_tar, zona)
                        match target_num:
                            case "1":
                                tar1 = int(num_tar)
                                if zona == "1":
                                    change_color_red_head(1)
                                if zona == "2":
                                    change_color_red(1)

                                t1 = threading.Timer(5.0, relay_trigger, args=[1])
                                t1.start()

                            case "2":
                                print("Мишень №2 поражена")
                                tar2 = int(num_tar)
                                # Голова и туловище в один цвет, так как у гонга нет разделения на области. Идет сообщение вида 2-M-2.
                                change_color_red_head(2)
                                change_color_red(2)
                                t21 = threading.Timer(1.0, change_color_green, args=[2])
                                t22 = threading.Timer(1.0, change_color_green_head, args=[2])
                                t21.start()
                                t22.start()

                            case "3":
                                tar3 = int(num_tar)
                                if zona == "1":
                                    change_color_red_head(3)
                                if zona == "2":
                                    change_color_red(3)

                                t3 = threading.Timer(5.0, relay_trigger, args=[3])
                                t3.start()

                            case "4":
                                tar4 = int(num_tar)
                                if zona == "1":
                                    change_color_red_head(4)
                                if zona == "2":
                                    change_color_red(4)

                                t4 = threading.Timer(5.0, relay_trigger, args=[4])
                                t4.start()

                    set_new_text_label()  # Обновляем данные о поражениях

        except Exception as e:
            print(f'Потеряно подключение телеметрии {e}')


def reset_target(number_of_target: int):
    global tar1, tar2, tar3, tar4, tarreset1, tarreset2, tarreset3, tarreset4
    match number_of_target:
        case 1:
            tarreset1 = tar1
        case 2:
            tarreset2 = tar2
        case 3:
            tarreset3 = tar3
        case 4:
            tarreset4 = tar4

    set_new_text_label()


telemetry_thread = threading.Thread(target=get_telemetry, daemon=True)
telemetry_thread.start()

form.buttonBox.accepted.connect(accept)
form.buttonBox.rejected.connect(rejected)

apply_labels_text()

form.pushButton1.clicked.connect(lambda: trigger_async(1))
form.pushButton2.clicked.connect(lambda: trigger_async(2))
form.pushButton3.clicked.connect(lambda: trigger_async(3))
form.pushButton4.clicked.connect(lambda: trigger_async(4))
form.pushButtonAct.clicked.connect(lambda: change_color_red(4))

form.pushButtonHead1.clicked.connect(lambda: trigger_async(1))
form.pushButtonHead2.clicked.connect(lambda: trigger_async(2))
form.pushButtonHead3.clicked.connect(lambda: trigger_async(3))
form.pushButtonHead4.clicked.connect(lambda: trigger_async(4))

form.resetButton1.clicked.connect(lambda: reset_target(1))
form.resetButton2.clicked.connect(lambda: reset_target(2))
form.resetButton3.clicked.connect(lambda: reset_target(3))
form.resetButton4.clicked.connect(lambda: reset_target(4))

app.exec()
