-- Счетчик сообщений M, начинается с 1
local count_m = 1
-- Интервал отправки в миллисекундах (7 секунд = 7000 мс)
local interval_ms = 7000

-- Инициализация генератора случайных чисел на основе текущего времени контроллера
math.randomseed(millis():toint())

function update()
  -- 1. Отправка первого сообщения
  gcs:send_text(0, "SHM4")

  -- 2. Генерация случайного числа N (1 или 2)
  local random_n = math.random(1, 2)

  -- 3. Формирование и отправка второго сообщения вида 4-M-N
  local message = string.format("4-%d-%d", count_m, random_n)
  gcs:send_text(0, message)

  -- Увеличение счетчика M на единицу для следующего цикла
  count_m = count_m + 1

  -- Повторный запуск функции через 7000 мс
  return update, interval_ms
end

-- Первый запуск через 7 секунд после инициализации скрипта
return update, interval_ms
