--[[ Training log — Tokyo Workshop (Rockbox Lua, iPod Classic)

Logs a run or a gym set by scroll-wheel picks and appends one line to
/Training/log.csv. The sync (steps/30_training.py) keeps a copy on the computer.

Rockbox Lua is integer-only: distances and weights are kept in tenths
(52 = 5.2 km, 625 = 62.5 kg) and formatted by hand.

CSV columns:
  date,time,type,activity,distance_km,duration_s,weight_kg,reps,sets
]]--

require "strftime"          -- provides os.date on Rockbox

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

-- ---------- main -----------------------------------------------------------
local sel = 1
while true do
    sel = pick("Training log", {"Log a run", "Log gym", "Recent"}, sel)
    if not sel then break end
    if sel == 1 then log_run()
    elseif sel == 2 then log_gym()
    else recent() end
end
