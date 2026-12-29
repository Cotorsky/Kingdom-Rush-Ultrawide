-- Mobile-style world camera. The HUD uses its original independent scale.
local state
local function active()
 local g=rawget(_G,"game")
 if g and main.handler and main.handler.active_item==g and g.store and g.game_ref_origin and g.screen_h and g.screen_w/g.screen_h>16/9+0.0001 then return g end
end
local function bound(v,a,b) return math.max(a,math.min(b,v)) end
local function apply(g,s)
 local k=s.base*s.z
 local x=(s.w-g.ref_w*k)/2
 local span=s.h*(s.z-1)
 s.top=bound(s.top,0,span)
 g.game_scale=k
 g.game_ref_origin.x=x
 g.game_ref_origin.y=s.top-span
 g.camera=s.cam
 s.cam.x=s.w/2-x
 s.cam.y=s.h/2+s.top
end
local function camera(g)
 if not state or state.store~=g.store or state.origin~=g.game_ref_origin then
  local w,h=g.screen_w,g.screen_h
  local z=math.min(MAX_SCREEN_ASPECT,w/h)/(16/9)
  state={game=g,store=g.store,origin=g.game_ref_origin,w=w,h=h,base=h/g.ref_h,z=z,full=z,top=h*(z-1)/2,cam={zoom=1,clamp=function() end}}
  apply(g,state)
 end
 return state
end
local function locked(g,s)
 local ui=package.loaded.game_gui
 if not ui or ui.game~=g then return true end
 local menu=ui.towermenu
 if menu and not menu.hidden then
  local margin=math.max(114,menu.size.y*.65)
  local y=menu.pos.y
  local shift=bound(y,margin,ui.sh-margin)-y
  if math.abs(shift)>.01 then
   local prev=s.top
   s.top=prev-shift*ui.gui_scale
   apply(g,s)
   local actual=(prev-s.top)/ui.gui_scale
   menu.pos.y=y+shift
   for _,key in ipairs({"tower_range","tower_range_upgrade","rallyrange","rallyflag"}) do
    local a=ui[key]
    if a and not a.hidden and a.pos~=menu.pos then a.pos.y=a.pos.y+actual end
   end
  end
  return true
 end
 return (ui.pauseview and not ui.pauseview.hidden) or (ui.defeatview and not ui.defeatview.hidden) or (ui.victoryview and not ui.victoryview.hidden) or (ui.notiview and not ui.notiview.hidden)
end
local oldUpdate=love.update
love.update=function(dt,...)
 oldUpdate(dt,...)
 local g=active()
 if not g then
  if state and state.game.camera==state.cam then state.game.camera=nil end
  state=nil;return end
 local s=camera(g)
 if locked(g,s) or s.z<=1 or not love.window.hasMouseFocus() or not love.window.hasFocus() then return end
 local x,y=love.mouse.getPosition()
 local edge=math.max(16,s.h*.045)
 if x<s.w*.09 or x>s.w*.91 then return end
 local v=bound((y-s.h+edge)/edge,0,1)-bound((edge-y)/edge,0,1)
 if v~=0 then
  s.top=s.top+v*math.min(dt,.05)*s.h*.85
  apply(g,s)
 end
end
local oldWheel=love.wheelmoved
love.wheelmoved=function(x,y)
 local g=active()
 if not g or y==0 then return oldWheel(x,y) end
 local s=camera(g)
 if locked(g,s) then return end
 local z=bound(s.z+y*math.max(.075,(s.full-1)/4),1,s.full)
 local my=love.mouse.getY()
 s.top=(my+s.top)*z/s.z-my
 s.z=z
 apply(g,s)
end
