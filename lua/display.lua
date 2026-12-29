-- Keep the game's coordinate system and input mapping. The director handles clamping.
assert(love.filesystem.load("kr00.lua"))(...)
MAX_SCREEN_ASPECT = 32/9
local window = love.window
local modes, mode = window.getFullscreenModes, window.setMode
window.getFullscreenModes = function(display)
 local list = modes(display or 1) or {}
 local dw, dh = window.getDesktopDimensions(display or 1)
 local function add(w,h)
  if not w or not h or w<640 or h<480 or w>dw or h>dh or w/h>MAX_SCREEN_ASPECT or w/h<4/3 then return end
  for _,v in ipairs(list) do if v.width==w and v.height==h then return end end
  list[#list+1]={width=w,height=h}
 end
 add(dw,dh)
 for _,r in ipairs({0.9,0.8,0.75,0.66666667,0.5}) do
  add(math.floor(dw*r/2)*2,math.floor(dh*r/2)*2)
 end
 for _,size in ipairs({{1280,540},{1536,648},{1720,720},{1920,810},{2048,864},{2560,1080},{3440,1440},{3840,1620}}) do add(unpack(size)) end
 local path=os.getenv("LOCALAPPDATA")
 if path then
  local f=io.open(path.."/KR-Trilogy-Window.txt","r")
  if f then
   local line=f:read(64) or "";f:close()
   local w,h=line:match("(%d+)%s*[xX]%s*(%d+)")
   add(tonumber(w),tonumber(h))
  end
 end
 return list
end
window.setMode=function(w,h,o)
 if o and o.fullscreen then
  o.fullscreentype="desktop"
  w,h=window.getDesktopDimensions()
 end
 return mode(w,h,o)
end
