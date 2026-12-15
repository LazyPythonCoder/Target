---@diagnostic disable: param-type-mismatch
---@diagnostic disable: need-check-nil
---@diagnostic disable: cast-local-type

local analog_in = analog:channel()
local baud_rate = 9600

if not analog_in:set_pin(8) then 
  gcs:send_text(0, "Invalid analog pin")
end

local port = assert(serial:find_serial(0), "Could not find Scripting Serial Port")
port:begin(baud_rate)
port:set_flow_control(0)

local rx_buffer = ""
local was_high = false

function update()
  -- 1. Ловим только момент начала 2-секундного импульса (передний фронт)
  local vav = analog_in:voltage_average()
  local is_high = (vav > 1.0)

  if is_high and not was_high then
    -- Читаем уровень PWM на 7-м канале (RC7)
    local rc7_pwm = rc:get_pwm(7)

    -- Переводим в Hold только если сигнал валидный (> 0) и меньше 1500
    if rc7_pwm and rc7_pwm > 0 and rc7_pwm < 1500 then
      vehicle:set_mode(4) -- Переводим ровер в режим Hold
    end

    -- Сообщение отправляется в любом случае при появлении импульса > 1В
    gcs:send_text(0, "SHM1") 
  end
  was_high = is_high

  -- 2. Читаем UART до символа перевода строки \n
  local n_bytes = port:available()
  while n_bytes > 0 do
    local byte = port:read()
    n_bytes = n_bytes - 1

    if byte >= 0 then
      local char = string.char(byte)
      if char == "\n" then
        local clean_msg = rx_buffer:gsub("\r", "")
        if #clean_msg > 0 then
          gcs:send_text(0, clean_msg) -- Отправляем чистое 1-M-L
        end
        rx_buffer = ""
      else
        rx_buffer = rx_buffer .. char
        if #rx_buffer > 64 then
          rx_buffer = ""
        end
      end
    end
  end

  -- Опрашиваем каждые 50 мс для мгновенной остановки и без потерь байтов
  return update, 50
end

return update, 50
