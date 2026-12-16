--[[ Agenda — Tokyo Workshop (Rockbox Lua, iPod Classic)

Shows the next 14 days from /.rockbox/agenda/agenda.txt (written by the
sync, steps/10_calendar.py), filtered live against the iPod clock,
with a countdown to the next event. Select refreshes; Menu exits.

agenda.txt: tab-separated  start(YYYYMMDDHHMM) end allday(0/1) key label title
Rockbox Lua is 5.1 and integer-only.
]]--

require "strftime"          -- provides os.date on Rockbox

local FILE = "/.rockbox/agenda/agenda.txt"

local function fields(line)
    local t = {}
    for f in (line .. "\t"):gmatch("([^\t]*)\t") do t[#t + 1] = f end
    return t
end

local function stamp_time(s)        -- "YYYYMMDDHHMM" -> os.time value
    return os.time({year = tonumber(s:sub(1, 4)), month = tonumber(s:sub(5, 6)),
                    day = tonumber(s:sub(7, 8)), hour = tonumber(s:sub(9, 10)),
                    min = tonumber(s:sub(11, 12)), sec = 0})
end

local function load()
    local f = io.open(FILE, "r")
    if not f then return nil end
    local list = {}
    for raw in f:lines() do
        local line = raw:gsub("\r", "")
        local e = fields(line)
        if #e >= 6 then
            list[#list + 1] = {start = e[1], stop = e[2], allday = (e[3] == "1"),
                               key = e[4], label = e[5], title = e[6]}
        end
    end
    f:close()
    return list
end

local function countdown(mins)
    if mins < 60 then return mins .. " min" end
    local h, m = math.floor(mins / 60), mins % 60
    if h < 48 then return h .. " h " .. m .. " min" end
    return math.floor(h / 24) .. " days"
end

local function day_heading(stamp, today, tomorrow)
    local d = stamp:sub(1, 8)
    if d == today then return "Today" end
    if d == tomorrow then return "Tomorrow" end
    return os.date("%a %e %b", stamp_time(stamp)):gsub("  ", " ")
end

local function build(events)
    local now_t = os.time()
    local now = os.date("%Y%m%d%H%M", now_t)
    local today = now:sub(1, 8)
    local tomorrow = os.date("%Y%m%d", now_t + 24 * 3600)
    local items, next_line = {}, nil
    local last_day = nil

    for _, e in ipairs(events) do
        if e.stop > now then
            if not next_line then
                if e.start <= now then
                    next_line = "Now · " .. e.title
                else
                    local mins = math.floor((stamp_time(e.start) - now_t) / 60)
                    next_line = "Next · in " .. countdown(mins) .. " · " .. e.title
                end
            end
            local d = e.start:sub(1, 8)
            if d ~= last_day then
                items[#items + 1] = "— " .. day_heading(e.start, today, tomorrow) .. " —"
                last_day = d
            end
            local when = e.allday and "All day" or (e.start:sub(9, 10) .. ":" .. e.start:sub(11, 12))
            items[#items + 1] = when .. "  " .. e.title .. " · " .. e.label
        end
    end
    if #items == 0 then return {"Nothing coming up"} end
    table.insert(items, 1, next_line)
    return items
end

local events = load()
if not events then
    rb.splash(3 * rb.HZ, "No agenda yet. Run the sync on your computer")
    return
end

local sel = 1
while true do
    local s = rb.do_menu("Agenda", build(events), sel - 1, false)
    if s == nil or s < 0 then break end
    sel = s + 1                      -- Select = refresh (countdown updates)
end
