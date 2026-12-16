--[[ Training log — Tokyo Workshop (Rockbox Lua, iPod Classic)

Logs a run or a gym set by scroll-wheel picks and appends one line to
/Training/log.csv. The sync (steps/30_training.py) keeps a copy on the computer.

Rockbox Lua is integer-only: distances and weights are kept in tenths
(52 = 5.2 km, 625 = 62.5 kg) and formatted by hand.

CSV columns:
  date,time,type,activity,distance_km,duration_s,weight_kg,reps,sets
]]--

require "strftime"          -- provides os.date on Rockbox
require "actions"           -- rb.actions / rb.contexts for the timers

local DIR    = "/Training"
local LOG    = DIR .. "/log.csv"
local EXFILE = DIR .. "/exercises.txt"
local HEADER = "date,time,type,activity,distance_km,duration_s,weight_kg,reps,sets"
local DEFAULT_EXERCISES = {"Squat", "Bench press", "Deadlift", "Overhead press",
                           "Row", "Pull-ups", "Push-ups"}

-- ---------- helpers ---------------------------------------------------------
local function tenths(n)            -- 52 -> "5.2"
    return string.format("%d.%d", math.floor(n / 10), n % 10)
end

local function parse_tenths(s)      -- "5.2" -> 52, "60" -> 600, "" -> nil
    if not s or s == "" then return nil end
    local whole, frac = s:match("^(%d+)%.?(%d?)")
    if not whole then return nil end
    return tonumber(whole) * 10 + (tonumber(frac) or 0)
end

local function mmss(sec)
    return string.format("%d:%02d", math.floor(sec / 60), sec % 60)
end

local function split(line)
    local t = {}
    for field in (line .. ","):gmatch("([^,]*),") do t[#t + 1] = field end
    return t
end

-- Scroll-wheel picker over a list of labels. Returns 1-based index or nil.
local function pick(title, labels, start)
    local s = rb.do_menu(title, labels, (start or 1) - 1, false)
    if s == nil or s < 0 then return nil end
    return s + 1
end

local function range_labels(from, to, step, fmt)
    local labels, values = {}, {}
    local v = from
    while v <= to do
        values[#values + 1] = v
        labels[#labels + 1] = fmt(v)
        v = v + step
    end
    return labels, values
end

local function index_of(values, v, fallback)
    for i, x in ipairs(values) do if x == v then return i end end
    return fallback or 1
end

-- ---------- storage --------------------------------------------------------
local function read_lines(path)
    local f = io.open(path, "r")
    if not f then return {} end
    local lines = {}
    for raw in f:lines() do
        local line = raw:gsub("\r", "")
        if line ~= "" then lines[#lines + 1] = line end
    end
    f:close()
    return lines
end

local function exercises()
    local list = {}
    for _, l in ipairs(read_lines(EXFILE)) do
        if not l:match("^#") then list[#list + 1] = l end
    end
    if #list == 0 then list = DEFAULT_EXERCISES end
    return list
end

local function entries()
    local out = {}
    for i, l in ipairs(read_lines(LOG)) do
        if not (i == 1 and l:match("^date,")) then out[#out + 1] = split(l) end
    end
    return out
end

local function append(fields)
    local existing = io.open(LOG, "r")
    local need_header = true
    if existing then
        need_header = (existing:read("*l") == nil)
        existing:close()
    end
    local f = io.open(LOG, "a")
    if not f then
        rb.splash(3 * rb.HZ, "Can't write " .. LOG)
        return false
    end
    if need_header then f:write(HEADER, "\n") end
    f:write(table.concat(fields, ","), "\n")
    f:close()
    return true
end

local function now()
    return os.date("%Y-%m-%d"), os.date("%H:%M")
end

-- ---------- flows ----------------------------------------------------------
local function log_run()
    -- defaults: the last run
    local last_d, last_t = 50, 1800
    for _, e in ipairs(entries()) do
        if e[3] == "run" then
            last_d = parse_tenths(e[5]) or last_d
            last_t = tonumber(e[6]) or last_t
        end
    end

    local kl, kv = range_labels(0, 60, 1, function(v) return v .. " km" end)
    local k = pick("Distance · km", kl, index_of(kv, math.floor(last_d / 10)))
    if not k then return end
    local tl, tv = range_labels(0, 9, 1, function(v) return kv[k] .. "." .. v .. " km" end)
    local t = pick("Distance · tenths", tl, index_of(tv, last_d % 10))
    if not t then return end
    local dist = kv[k] * 10 + tv[t]

    local ml, mv = range_labels(0, 300, 1, function(v) return v .. " min" end)
    local m = pick("Time · minutes", ml, index_of(mv, math.floor(last_t / 60)))
    if not m then return end
    local sl, sv = range_labels(0, 59, 1, function(v) return string.format("%d:%02d", mv[m], v) end)
    local s = pick("Time · seconds", sl, index_of(sv, last_t % 60))
    if not s then return end
    local dur = mv[m] * 60 + sv[s]

    local pace = (dist > 0) and ("  ·  " .. mmss(math.floor(dur * 10 / dist)) .. "/km") or ""
    local summary = tenths(dist) .. " km  ·  " .. mmss(dur) .. pace
    if pick("Save run?", {"Save  " .. summary, "Discard"}) ~= 1 then return end

    local d, tm = now()
    if append({d, tm, "run", "Run", tenths(dist), tostring(dur), "", "", ""}) then
        rb.splash(rb.HZ, "Saved  " .. summary)
    end
end

local function log_gym()
    local list = exercises()
    local ex = pick("Exercise", list)
    if not ex then return end
    local name = list[ex]

    local last_w, last_r, last_s = 200, 8, 3          -- 20.0 kg, 8 reps, 3 sets
    for _, e in ipairs(entries()) do
        if e[3] == "gym" and e[4] == name then
            last_w = parse_tenths(e[7]) or last_w
            last_r = tonumber(e[8]) or last_r
            last_s = tonumber(e[9]) or last_s
        end
    end

    local wl, wv = range_labels(0, 3000, 25, function(v) return tenths(v) .. " kg" end)
    local w = pick(name .. " · weight", wl, index_of(wv, last_w))
    if not w then return end
    local rl, rv = range_labels(1, 50, 1, function(v) return v .. " reps" end)
    local r = pick(name .. " · reps", rl, index_of(rv, last_r))
    if not r then return end
    local sl, sv = range_labels(1, 10, 1, function(v) return v .. " sets" end)
    local s = pick(name .. " · sets", sl, index_of(sv, last_s))
    if not s then return end

    local summary = name .. "  ·  " .. tenths(wv[w]) .. " kg  ·  " .. sv[s] .. "×" .. rv[r]
    if pick("Save set?", {"Save  " .. summary, "Discard"}) ~= 1 then return end

    local d, tm = now()
    if append({d, tm, "gym", name, "", "", tenths(wv[w]), tostring(rv[r]), tostring(sv[s])}) then
        rb.splash(rb.HZ, "Saved")
    end
end

local function recent()
    local all, labels = entries(), {}
    for i = #all, math.max(1, #all - 19), -1 do
        local e = all[i]
        if e[3] == "run" then
            labels[#labels + 1] = e[1]:sub(6) .. "  Run " .. e[5] .. " km " .. mmss(tonumber(e[6]) or 0)
        else
            labels[#labels + 1] = e[1]:sub(6) .. "  " .. e[4] .. " " .. e[7] .. "kg " .. e[9] .. "×" .. e[8]
        end
    end
    if #labels == 0 then labels = {"Nothing logged yet"} end
    pick("Recent", labels)
end


-- ---------- gym timers (Rest timer + Stopwatch) ----------------------------
-- Full-screen, Tokyo Workshop colours, big digits. Backlight held on while
-- a timer runs. Select = start/pause, Menu/Back = leave.
local FONT_BIG   = "/.rockbox/fonts/64-Workshop-Digits.fnt"   -- digits only
local C = {}
local function colours()
    C.bg    = rb.lcd_rgbpack(0x31, 0x35, 0x31)   -- exactly the theme's grey on this screen
    C.cream = rb.lcd_rgbpack(0xE6, 0xD7, 0xBD)
    C.sage  = rb.lcd_rgbpack(0xA3, 0xAD, 0x8F)
    C.muted = rb.lcd_rgbpack(0xA5, 0xA3, 0x9C)
    C.rust  = rb.lcd_rgbpack(0xB5, 0x53, 0x2A)
    C.track = rb.lcd_rgbpack(0x4A, 0x4A, 0x46)
end

-- The theme already keeps this font in memory, so this only borrows it. Don't load a font of
-- our own here: Rockbox lends all free memory to the music, so it fails, and loading one of the
-- theme's larger fonts makes the lock screen use the wrong one. Without the theme: plain digits.
local FB = -1
local function load_fonts()
    if FB < 0 then FB = rb.font_load(FONT_BIG) or -1 end
end

local function fonts()
    for _ = 1, 10 do
        load_fonts()
        if FB >= 0 then break end
        rb.sleep(rb.HZ / 10)
    end
    return (FB >= 0) and FB or rb.FONT_UI, rb.FONT_UI
end

local function centred(text, font, y, colour)
    rb.lcd_setfont(font)
    rb.lcd_set_foreground(colour)
    local _, w = rb.font_getstringsize(text, font)
    rb.lcd_putsxy(math.floor((rb.LCD_WIDTH - w) / 2), y, text)
end

-- title (sage), big time (cream or rust), optional progress 0..1000, hint line
local function screen(title, big_text, big_colour, progress, hint, fb, fs)
    rb.lcd_set_background(C.bg)
    rb.lcd_clear_display()
    centred(title, fs, 34, C.sage)
    centred(big_text, fb, 78, big_colour)
    if progress then
        local x, y, w = 40, 160, rb.LCD_WIDTH - 80
        rb.lcd_set_foreground(C.track)
        rb.lcd_fillrect(x, y, w, 4)
        rb.lcd_set_foreground(C.rust)
        rb.lcd_fillrect(x, y, math.floor(w * progress / 1000), 4)
    end
    centred(hint, fs, 196, C.muted)
    rb.lcd_update()
end

local function chime()
    for _ = 1, 3 do
        rb.beep_play(1760, 180, 6000)
        rb.sleep(rb.HZ / 3)
    end
end

local function finish()
    rb.backlight_use_settings()
    rb.lcd_setfont(rb.FONT_UI)
end

local REST_SECS = {30, 45, 60, 90, 120, 150, 180, 240, 300}
local last_rest = 90

local function rest_timer()
    local labels = {}
    for i, v in ipairs(REST_SECS) do labels[i] = mmss(v) end
    local i = pick("Rest timer", labels, index_of(REST_SECS, last_rest, 4))
    if not i then return end
    local total = REST_SECS[i]
    last_rest = total
    colours()
    local fb, fs = fonts()
    rb.backlight_force_on()
    local HZ = rb.HZ
    local ends = rb.current_tick() + total * HZ
    local paused_left = nil
    local A = rb.actions
    while true do
        local left_ticks = paused_left or (ends - rb.current_tick())
        if left_ticks <= 0 then
            screen("Rest over", "0:00", C.rust, 1000, "Back to it", fb, fs)
            chime()
            rb.sleep(HZ)
            break
        end
        local left = math.floor((left_ticks + HZ - 1) / HZ)
        screen(paused_left and "Rest · paused" or "Rest", mmss(left),
               left <= 5 and C.rust or C.cream,
               1000 - math.floor(left_ticks * 1000 / (total * HZ)),
               paused_left and "Select resume · Menu stop" or "Select pause · Menu stop", fb, fs)
        local act = rb.get_action(rb.contexts.CONTEXT_STD, HZ / 5)
        if act == A.ACTION_STD_CANCEL or act == A.ACTION_STD_MENU then break
        elseif act == A.ACTION_STD_OK then
            if paused_left then
                ends = rb.current_tick() + paused_left
                paused_left = nil
            else
                paused_left = ends - rb.current_tick()
            end
        end
    end
    finish()
end

local function stopwatch()
    colours()
    local fb, fs = fonts()
    rb.backlight_force_on()
    local HZ, A = rb.HZ, rb.actions
    local running, started, banked = false, 0, 0     -- banked = ticks before the current run
    while true do
        local t = banked + (running and (rb.current_tick() - started) or 0)
        local secs = math.floor(t / HZ)
        local text = mmss(secs) .. "." .. tostring(math.floor((t % HZ) * 10 / HZ))
        local hint = running and "Select pause · Menu stop"
                     or (t > 0 and "Select resume · Prev reset" or "Select start · Menu stop")
        screen(running and "Stopwatch" or (t > 0 and "Stopwatch · paused" or "Stopwatch"),
               text, running and C.cream or C.sage, nil, hint, fb, fs)
        local act = rb.get_action(rb.contexts.CONTEXT_STD, HZ / 10)
        if act == A.ACTION_STD_CANCEL or act == A.ACTION_STD_MENU then break
        elseif act == A.ACTION_STD_OK then
            if running then
                banked = banked + (rb.current_tick() - started)
                running = false
            else
                started = rb.current_tick()
                running = true
            end
        elseif act == A.ACTION_STD_PREV and not running then
            banked = 0
        end
    end
    finish()
end

-- ---------- main -----------------------------------------------------------
load_fonts()                 -- early first attempt (see load_fonts)
local sel = 1
while true do
    sel = pick("Training log", {"Log a run", "Log gym", "Rest timer", "Stopwatch", "Recent"}, sel)
    if not sel then break end
    if sel == 1 then log_run()
    elseif sel == 2 then log_gym()
    elseif sel == 3 then rest_timer()
    elseif sel == 4 then stopwatch()
    else recent() end
end

-- Hand the font back, so the theme isn't mixed up after the app closes.
rb.lcd_setfont(rb.FONT_UI)
if FB >= 0 then rb.font_unload(FB) end
