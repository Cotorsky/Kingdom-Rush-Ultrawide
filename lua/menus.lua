-- Only the backdrop is enlarged. Child buttons and dialogs retain native coordinates.
local function slotsLayout(a)
 local bg=a.window.children[1]
 if not bg or bg.id~="bg_view" or bg.wideReady or not bg._draw_self then return end
 local z=a.sw/bg.size.x
 local first=bg.image_name=="homeMenu_bg"
 local function cover(view)
  local drawSelf=view._draw_self
  view._draw_self=function(self,...)
   love.graphics.push()
   love.graphics.translate(960*(1-z),(first and 280 or 0)*(1-z))
   love.graphics.scale(z,z)
   drawSelf(self,...)
   love.graphics.pop()
  end
 end
 cover(bg)
 if not first then
  local shift=z>1.5 and (a.sw*.5-930) or -math.min(230,(z-1)*405)
  for _,v in ipairs({a.banner,a.slot_panel}) do
   if v and v.anchor then v.anchor.x=v.anchor.x-shift end
  end
 end
 for _,c in ipairs(bg.children) do
  if c.id=="main_menu_subtitle_cn" then cover(c) end
 end
 bg.wideReady=true
end
local function mapCamera(a)
 local m=a.map_view
 if not m or not m.size or m.size.x<1 then return end
 if not m.wideCam then
  local z=a.sw/m.size.x
  local top=(z*m.size.y-a.sh)/2
  local flag
  for _,layer in ipairs(m.children or {}) do
   for _,f in ipairs(layer.children or {}) do
    if tostring(f):find("LevelFlagView",1,true) then flag=f end
   end
  end
  if flag then top=flag.pos.y*z-a.sh/2 end
  m.wideCam={full=z,z=z,top=top}
 end
 return m.wideCam
end
local function placeMap(a,s)
 local m=a.map_view
 s.top=bound(s.top,0,math.max(0,m.size.y*s.z-a.sh))
 m.scale.x=s.z;m.scale.y=s.z
 m.pos.x=(a.sw-m.size.x*s.z)/2
 m.pos.y=-s.top
end
local function blocked(a)
 for _,v in ipairs(a.window.children) do
  if v~=a.map_view and not v.hidden and v.size.x>=a.sw-1 and v.size.y>=a.sh-1 then return true end
 end
 return false
end
local function scene()
 local a=main.handler and main.handler.active_item
 if a and a.window and a.sw and a.sh and a.sw/a.sh>16/9+.0001 then return a end
end
local tick,scroll=love.update,love.wheelmoved
love.update=function(dt,...)
 tick(dt,...)
 local a=scene()
 if not a then return end
 if a.item_name=="slots" then slotsLayout(a)
 elseif a.item_name=="map" then
  local s=mapCamera(a)
  if not s then return end
  if not blocked(a) and love.window.hasMouseFocus() and love.window.hasFocus() then
   local w,h=love.graphics.getDimensions()
   local x,y=love.mouse.getPosition()
   local edge=math.max(16,h*.05)
   if x>w*.09 and x<w*.91 then
    local v=bound((y-h+edge)/edge,0,1)-bound((edge-y)/edge,0,1)
    s.top=s.top+v*math.min(dt,.05)*a.sh*.85
   end
  end
  placeMap(a,s)
 end
end
love.wheelmoved=function(x,y)
 local a=scene()
 if a and a.item_name=="map" and y~=0 and not blocked(a) then
  local s=mapCamera(a)
  if s then
   local z=bound(s.z+y*math.max(.075,(s.full-1)/4),1,s.full)
   local my=love.mouse.getY()*a.sh/love.graphics.getHeight()
   s.top=(my+s.top)*z/s.z-my;s.z=z;placeMap(a,s)
   return
  end
 end
 return scroll(x,y)
end
