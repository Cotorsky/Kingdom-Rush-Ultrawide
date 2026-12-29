local function current()
 return main.handler and main.handler.active_item
end
local function bound(v,l,h) return math.max(l,math.min(v,h)) end
local function cover(a)
 local win=a.window
 if not win or not win.children or win.size.x/win.size.y<=16/9+.0001 then return end
 for _,v in ipairs(win.children) do
  if v.id=="group_loading_desktop" then
   for _,img in ipairs(v.children) do
    if img.id=="loading_bg" then
     local z=math.max((win.size.x+2)/img.size.x,win.size.y/img.size.y)
     img.scale.x=z;img.scale.y=z
    end
   end
  elseif v.id=="bg_exo_main" or v.id=="bg_exo_tentacles" then
   local z=math.max(1,win.size.x/1550)
   v.scale.x=z;v.scale.y=z
  end
 end
end
local paint=love.draw
love.draw=function(...)
 local a=current()
 if a and (a==package.loaded.screen_loading or a==package.loaded.screen_slots) then cover(a) end
 return paint(...)
end
local function world()
 local g=current()
 if g and g==rawget(_G,"game") and g.camera and g.screen_w/g.screen_h>16/9+.0001 then return g,g.camera end
end
local function init(g,c)
 if not c.wideZoom then
  c.wideZoom=math.min(2,g.screen_w/g.screen_h*9/16)
  c.max_zoom=math.max(c.wideZoom,c.max_zoom)
  c.min_zoom=1;c.min_zoom_clamp=1
  c.zoom=c.wideZoom
 end
end
local update,wheel=love.update,love.wheelmoved
love.update=function(dt,...)
 update(dt,...)
 local g,c=world()
 if not g then return end
 init(g,c)
 if love.window.hasMouseFocus() and love.window.hasFocus() then
  local x,y=love.mouse.getPosition()
  local edge=g.screen_h*.05
  if x>g.screen_w*.09 and x<g.screen_w*.91 then
   local v=bound((y-g.screen_h+edge)/edge,0,1)-bound((edge-y)/edge,0,1)
   c.y=c.y+v*g.screen_h*math.min(.05,dt)*.85/c.zoom
  end
 end
 c:clamp()
end
love.wheelmoved=function(x,y)
 local g,c=world()
 if not g then return wheel(x,y) end
 init(g,c)
 c.zoom=bound(c.zoom+y*math.max(.08,(c.wideZoom-1)/4),1,c.wideZoom)
 c:clamp()
end
local function map()
 local a=current()
 if a and a==package.loaded.screen_map and a.window and a.sw and a.sw/a.sh>16/9+.0001 then
  local m=a.window.children[1]
  if m and m.id=="map_view" and m.size.x>0 then return m,a end
 end
end
local function mapPos(m,a)
 local w,h=m.size.x*m.scale.x,m.size.y*m.scale.y
 m.pos.x=w<=a.sw and (a.sw-w)/2 or bound(m.pos.x,a.sw-w,0)
 m.pos.y=h<=a.sh and (a.sh-h)/2 or bound(m.pos.y,a.sh-h,0)
end
local function mapInput(a)
 for i,v in ipairs(a.window.children) do
  if i>3 and not v.hidden and v.size.x>=a.sw-1 and v.size.y>=a.sh-1 and v.alpha>0 then return false end
 end
 return true
end
local tick,scroll=love.update,love.wheelmoved
love.update=function(dt,...)
 tick(dt,...)
 local m,a=map()
 if not m then return end
 if love.window.hasMouseFocus() and love.window.hasFocus() and mapInput(a) then
  local x,y=love.mouse.getPosition()
  local w,h=love.graphics.getDimensions()
  if x>w*.09 and x<w*.91 then
   local e=h*.05
   local v=bound((y-h+e)/e,0,1)-bound((e-y)/e,0,1)
   m.pos.y=m.pos.y-v*a.sh*math.min(.05,dt)*.85
  end
 end
 mapPos(m,a)
end
love.wheelmoved=function(x,y)
 local m,a=map()
 if not m or not mapInput(a) then return scroll(x,y) end
 local z=bound(m.scale.y+.09*y,a.sh/m.size.y,math.max(a.sw/m.size.x,1))
 local k=z/m.scale.y
 local mx,my=love.mouse.getPosition()
 mx=mx*a.sw/a.w;my=my*a.sh/a.h
 m.pos.x=mx-(mx-m.pos.x)*k;m.pos.y=my-(my-m.pos.y)*k
 m.scale.x=z;m.scale.y=z
 mapPos(m,a)
end
