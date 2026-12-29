-- Game-local controller support. Do not affect Windows or other processes.
do
 local is5=KR_GAME=="kr5"
 local beforeUpdate,beforeDraw=love.update,love.draw
 local pad,held,prev,screen,armed,ps,help,tip,notified
 local fx,fy,elapsed,repeatAt,repeatSign=0,0,0,0,0
 local labels={"a","b","x","y","start","back","leftshoulder","rightshoulder","leftstick","rightstick","dpup","dpdown","dpleft","dpright"}
 local function down(j,k) return j:isGamepadDown(k) end
 local function axis(j,k)
  local a=j:getGamepadAxis(k) or 0
  return math.abs(a)>.19 and (a<0 and -1 or 1)*((math.abs(a)-.19)/.81)^1.55 or 0
 end
 local function identify(j)
  local name=(j:getName() or ""):lower()
  local id=j:getGUID() or ""
  return name:find("dualsense") or name:find("dualshock") or name:find("wireless controller") or id:sub(9,12)=="4c05"
 end
 local function read(j)
  local p={lx=axis(j,"leftx"),ly=axis(j,"lefty"),rx=axis(j,"rightx"),ry=axis(j,"righty"),
    lt=j:getGamepadAxis("triggerleft") or 0,rt=j:getGamepadAxis("triggerright") or 0}
  local any=math.abs(p.lx)+math.abs(p.ly)+math.abs(p.rx)+math.abs(p.ry)>.01 or p.lt>.35 or p.rt>.35
  for _,k in ipairs(labels) do p[k]=down(j,k);any=any or p[k] end
  return p,any
 end
 local function pick()
  local found,inputs,score=nil,nil,-1
  for _,j in ipairs(love.joystick.getJoysticks()) do
   if j:isConnected() and j:isGamepad() then
    local p,any=read(j)
    local rank=(any and 10 or 0)+(j==pad and 2 or 0)+(identify(j) and 1 or 0)
    if rank>score then found,inputs,score=j,p,rank end
   end
  end
  return found,inputs,score>=10
 end
 local function tap(k)
  love.keypressed(k,k,false)
  if love.keyreleased then love.keyreleased(k,k) end
 end
 local function point(x,y)
  local w,h=love.graphics.getDimensions()
  x=math.floor(bound(x,1,w-2)+.5);y=math.floor(bound(y,1,h-2)+.5)
  local ox,oy=love.mouse.getPosition()
  love.mouse.setPosition(x,y)
  if love.mousemoved then love.mousemoved(x,y,x-ox,y-oy,false) end
 end
 local function click(btn)
  local x,y=love.mouse.getPosition()
  love.mousepressed(x,y,btn,false,1)
  love.mousereleased(x,y,btn,false,1)
 end
 local function reset()
  if held then
   local x,y=love.mouse.getPosition()
   if love.mousereleased then love.mousereleased(-100,-100,1,false,1) end
  end
  pad,held,prev,screen,help,tip=nil,nil,nil,nil,nil,nil
  repeatSign=0;fx=0;fy=0
 end
 local function snap(g,dir)
  if not g.store or not g.store.entities then return end
  local w,h=love.graphics.getDimensions()
  local mx,my=love.mouse.getPosition()
  local best,bx,by
  for _,e in pairs(g.store.entities) do
   if e.tower and e.pos and not e.pending_removal then
    local x=e.pos.x*g.game_scale+g.game_ref_origin.x
    local y=h-(e.pos.y*g.game_scale+g.game_ref_origin.y)
    if x>=0 and x<w and y>=0 and y<h then
     local dx,dy=x-mx,y-my
     local d=dx*dx+dy*dy
     if dir~=0 then
      if dx*dir<=3 then d=d+w*w*3 end
      d=d+dy*dy*1.4
     end
     if not best or d<best then best,bx,by=d,x,y end
    end
   end
  end
  if bx then point(bx,by) end
 end
 local function pan(a,p,dt)
  if math.abs(p.ry)<.002 then return end
  if is5 then
   local g,c=world()
   if g then
    c.y=c.y+p.ry*g.screen_h*dt/c.zoom
    c:clamp()
   else
    local v,m=map()
    if v and mapInput(m) then v.pos.y=v.pos.y-p.ry*m.sh*dt;mapPos(v,m) end
   end
  else
   local g=active()
   if g then
    local s=camera(g)
    if not locked(g,s) then s.top=s.top+p.ry*s.h*dt;apply(g,s) end
   elseif a and a.item_name=="map" and a.sw and a.sh and a.sw/a.sh>16/9+.0001 and not blocked(a) then
    local s=mapCamera(a)
    if s then s.top=s.top+p.ry*a.sh*dt;placeMap(a,s) end
   end
  end
 end
 local function startPos(a,launch)
  local w,h=love.graphics.getDimensions()
  if launch then point(w*.6,h*.72)
  elseif a and a.item_name=="slots" and a.banner and a.banner.children[1] then
   local b=a.banner;local c=b.children[1]
   point((a.sw/2-960+b.pos.x-b.anchor.x+c.pos.x+c.size.x/2)*w/a.sw,(b.pos.y-b.anchor.y+c.pos.y+c.size.y/2)*h/a.sh)
  else point(w*.5,h*.5) end
 end
 local target,modeId,moved,repeatDir,nextMove,holdUntil,lastPad,block,scope,focusTime=nil,nil,false,"",0,0,-10,false,nil,0
 local showing=false
 local untilNeutral=false
 local lastClick=-10
 local previousInput,drag=false,false
 local sx,sy,px,py=0,0,-1,-1
 local function clip(x,a,b) return math.min(b,math.max(a,x)) end
 local function position(obj)
  local x,y=obj.size.x*.5,obj.size.y*.5
  if tostring(obj):find("StageFlag5") then return obj:view_to_screen(0,-16) end
  if tostring(obj.id):find("toggle_difficulty_level") then return obj:view_to_screen(0,0) end
  if is5 and obj.anchor and obj.anchor.x==0 and obj.anchor.y==0 and tostring(obj):find("GG5Button") then
   for _,child in ipairs(obj.children or {}) do
    if not child.hidden and tostring(child.id):find("label") then return child:view_to_screen(child.size.x*.5,child.size.y*.5) end
   end
   x,y=0,0
  end
  return obj:view_to_screen(x,y)
 end
 local function getTargets(a,ui,game,w,h)
  local choices={}
  local win=game and ui and ui.window or a and a.window or main.handler.window
  if not win then return choices,"free" end
  local group,priority="menu",0
  if game then group="battle" end
  local function add(o,x,y,id,p,what)
   if not x or not y or x<3 or x>w-3 or y<3 or y>h-3 or p<priority then return end
   if p>priority then choices={};priority=p;group=what end
   choices[#choices+1]={id=o,x=x,y=y,tag=id}
  end
  local function walk(o,pr,what,level)
   if level>13 or not o or o.hidden or o.alpha==0 or not o.size then return end
   local cls=tostring(o):gsub("instance of class ","")
   local id=tostring(o.id)
   local name=id.." "..cls.." "..(o.image_name or "")
   local low=name:lower()
   if id:find("delete") or id:find("trash") or low:find("slot_delete") then return end
   if cls=="TowerMenu" or low:find("tower_menu ") or low:find("towermenu") then pr=6;what="ring" end
   if cls=="SlotView" or id=="slot_panel" or id=="group_slots_list" then pr=3;what="slots" end
   if cls:find("PopUp") or cls:find("Popup") or cls:find("DifficultyView") or cls:find("LevelSelect") or cls:find("PauseView") or cls:find("OptionsView") or cls:find("NotificationView") or cls:find("UpgradesView") or cls:find("AchievementsView") or cls:find("HeroRoom") or cls:find("StageSelect") or cls:find("StageInfo") or cls:find("LevelView") or cls:find("Encyclopedia") or cls:find("VictoryView") or cls:find("DefeatView") or cls:find("ShopView") or id=="notiview" or low:find("pause_menu") then
    pr=8;what="modal"
   end
   if cls=="DifficultyRoomView" or id=="difficulty_room_view" or cls:find("Confirmation") or cls:find("ConfirmDialog") then pr=11;what="dialog" end
   local flag=cls=="LevelFlagView" or cls=="StageFlag5"
   local button=(o.on_click and o.size.x>10 and o.size.y>10 and (cls:find("Button") or cls:find("GGImage") or pr>=3)) or flag
   if button and not o.disabled and o.enabled~=false and o.view_to_screen and not low:find("locked") and not low:find("unavailable") then
    if not game or pr>=3 then
     local x,y=position(o)
     if o.size.x<win.size.x*.78 and o.size.y<win.size.y*.88 then add(o,x,y,low,pr,what) end
    end
   end
   if o.children then for _,c in ipairs(o.children) do walk(c,pr,what,level+1) end end
  end
  if game then
   if not ui then return choices,"free" end
   local menu=ui.towermenu or ui.tower_menu
   if menu and not menu.hidden and menu.children then walk(menu,6,"ring",0) end
   if ui.pauseview and not ui.pauseview.hidden then walk(ui.pauseview,8,"modal",0) end
   if ui.notiview and not ui.notiview.hidden then walk(ui.notiview,8,"modal",0) end
   if ui.mode and ui.mode~="IDLE" and ui.mode~="TOWER_MENU" and ui.mode~="PAUSE" and ui.mode~="NOTIFICATION" and #choices==0 then return choices,"aim" end
   if is5 or #choices==0 then walk(win,0,"battle",0) end
   if #choices==0 and (ui.mode==nil or ui.mode=="IDLE") and a.store and a.store.entities then
    for _,e in pairs(a.store.entities) do
     if e.tower and e.pos and not e.pending_removal then
      local x,y
      if is5 and a.camera then
       local c=a.camera
       x=w/2+(e.pos.x*a.game_scale-c.x)*c.zoom
       y=h/2+((a.ref_h-e.pos.y)*a.game_scale-c.y)*c.zoom
      elseif a.game_ref_origin then
       x=e.pos.x*a.game_scale+a.game_ref_origin.x
       y=h-e.pos.y*a.game_scale-a.game_ref_origin.y
      end
-- @alliance-only
      if is5 and y and not (e.template_name or ""):find("holder") then y=y-a.game_scale*(a.camera and a.camera.zoom or 1)*28 end
      add(e,x,y,"tower",0,"battle")
     end
    end
   end
  else walk(win,0,"menu",0) end
  if #choices==0 then group="free" end
  if game and ui and ((ui.pauseview and not ui.pauseview.hidden) or ui.mode=="PAUSE") then
   for _,v in ipairs(choices) do
    if v.y>h*.56 and v.x>w*.53 then v.tag="resume" end
   end
  end
  return choices,group
 end
 local function choose(list,kind,x,y,dx,dy)
  local best,score
  local l=math.sqrt(dx*dx+dy*dy)
  for _,v in ipairs(list) do
   local ax,ay=v.x-x,v.y-y
   local d=math.sqrt(ax*ax+ay*ay)
   local q=d
   if l>0 then
    local facing=(ax*dx+ay*dy)/(math.max(d,1)*l)
    if d<5 or facing<.33 then q=nil else q=d*(1+5*(1-facing)) end
   elseif kind=="slots" and (v.tag:find("slot_used") or v.tag:find("slot_empty") or v.tag:find("button_slot")) then q=v.y-6000
   elseif kind=="dialog" and v.tag:find("difficulty_level_2") then q=-8000
   elseif kind=="modal" and v.tag:find("button_fight") then q=-8000
   elseif kind=="modal" and v.tag:find("startmode") then q=-7000
   elseif kind=="modal" and v.tag:find("resume") then q=-8000
   elseif v.tag:find("button_start") or v.tag:find("button_slot ") or v.tag:find("continue") or v.tag:find("resume") or v.tag:find("battle") or v.tag:find("stageflag") or v.tag:find("levelflag") or v.tag:find("button_ok") then q=q-5000
   elseif v.tag:find("quit") or v.tag:find("exit") or v.tag:find("restart") or v.tag:find("sell") or v.tag:find("shop") then q=q+9000 end
   if q and (not score or q<score) then best,score=v,q end
  end
  return best
 end
 local function focus(v)
  if not v then return end
  moved=false;target=v;focusTime=elapsed
  point(v.x,v.y);px,py=love.mouse.getPosition()
 end
 local function clickTarget()
  local x,y=love.mouse.getPosition()
  held=true
  love.mousepressed(x,y,1,false,1)
 end
 local function deSelect(ui,game)
  if game and ui and (scope=="ring" or scope=="aim" or ui.mode=="TOWER_MENU") then click(2)
  else tap("escape") end
 end
local function road(g,mx,my,w,h)
 local path=package.loaded.path_db
 if not path or not path.paths then return end
 local best,bx,by
 for pi,paths in pairs(path.paths) do
  if type(paths)=="table" and type(paths[1])=="table" then
   local first=path.visible_path_start_node and path.visible_path_start_node[pi]
   local last=path.visible_path_end_node and path.visible_path_end_node[pi]
   for i,p in ipairs(paths[1]) do
    if (type(first)~="number" or i>=first) and (type(last)~="number" or i<=last) and type(p)=="table" and p.x and p.y then
     local x,y
     if is5 and g.camera then
      local c=g.camera
      x=w/2+(p.x*g.game_scale-c.x)*c.zoom
      y=h/2+((g.ref_h-p.y)*g.game_scale-c.y)*c.zoom
     else
      x=p.x*g.game_scale+g.game_ref_origin.x
      y=h-p.y*g.game_scale-g.game_ref_origin.y
     end
     local d=(x-mx)^2+(y-my)^2
     if x>5 and x<w-6 and y>h*.07 and y<h*.90 and (not best or d<best) then best,bx,by=d,x,y end
    end
   end
  end
 end
 if bx then point(bx,by);px,py=love.mouse.getPosition();moved=true;target=nil end
end
 local function controller(dt)
  elapsed=elapsed+dt
  if not love.window.hasFocus() or not main.handler or not love.joystick then
   if pad then reset() end
   target=nil;showing=false;return
  end
  local j,p,any=pick()
  if not j then if pad then reset() end;target=nil;showing=false;return end
  local a=main.handler.active_item
  if type(a)~="table" then a=nil end
  local launch=main.handler==package.loaded.screen_settings
  local game=a and a==rawget(_G,"game")
  local ui=game and package.loaded.game_gui
  local now=a or main.handler
  if j~=pad or now~=screen then
   local changed=pad~=j
   if held and j~=pad then reset() end
   pad,ps,screen,armed,held,help=j,identify(j),now,false,nil,false
   target=nil;scope=nil;repeatSign=0;fx=0;fy=0;repeatDir="";moved=false
   prev=changed and {} or p
   if changed then notified=false end
  end
  local old=prev or {};prev=p
  if untilNeutral and not p.a and not p.b and not p.start then untilNeutral=false end
  local mx,my=love.mouse.getPosition()
  if any or held then
   if not showing then target=nil;scope=nil end
   lastPad=elapsed;showing=true
  elseif showing and px>=0 and (math.abs(mx-px)>4 or math.abs(my-py)>4) and elapsed-lastPad>.18 then showing=false;target=nil;help=false end
  px,py=mx,my
  if held and not p.a then love.mousereleased(mx,my,1,false,1);held=nil;holdUntil=elapsed+.17 end
  if not any and not held then
   repeatDir="";repeatSign=0
   if showing and target and type(target.id)=="table" and target.id.view_to_screen and not target.id.hidden and elapsed-focusTime<1.2 then
    local x,y=position(target.id)
    if x and y and x>0 and y>0 and x<love.graphics.getWidth() and y<love.graphics.getHeight() then target.x=x;target.y=y end
   end
   return
  end
  if not notified then tip=elapsed+2;notified=true end
  if p.back and not old.back then help=not help;tip=nil end
  if help then if p.b and not old.b then help=false end;return end
  if not launch and not a then return end
  if a and (a.item_name=="loading" or a==package.loaded.screen_loading) then return end
  local w,h=love.graphics.getDimensions()
  dt=math.min(dt,.04)
  local confirm=p.a and not old.a and not untilNeutral and elapsed-lastClick>.24
  local cancel=p.b and not old.b
  if launch and (confirm or (p.start and not old.start)) and not moved and main.handler.handle_play_button then
   untilNeutral=true;lastClick=elapsed;main.handler:handle_play_button();return
  end
  if p.start and not old.start then
   if launch and main.handler.handle_play_button then main.handler:handle_play_button()
   elseif a and a.item_name=="slots" then
    if is5 then point(w*.5,h*.86) else startPos(a,false) end
    click(1)
   else tap("escape") end
   target=nil;scope=nil;return
  end
  if cancel then
   if not launch then
    if game and ui and (ui.towermenu and not ui.towermenu.hidden or ui.mode=="TOWER_MENU") then click(2)
    elseif a and a.item_name=="slots" and a.slot_panel and not a.slot_panel.hidden and a.banner then startPos(a,false);click(1)
    else deSelect(ui,game) end
   end
   target=nil;scope=nil;return
  end
  local dx=(p.dpright and 1 or 0)-(p.dpleft and 1 or 0)
  local dy=(p.dpdown and 1 or 0)-(p.dpup and 1 or 0)
  local directional=dx~=0 or dy~=0
  local stick=math.max(math.abs(p.lx),math.abs(p.ly))
  local edge=stick>.19 or directional
  local quick=(p.rightstick and not old.rightstick) or (not is5 and ((p.leftshoulder and not old.leftshoulder) or (p.rightshoulder and not old.rightshoulder)))
  local look=math.abs(p.ry)>.02 or p.lt>.4 or p.rt>.4
  if held then edge=false;quick=false end
  if elapsed<holdUntil and confirm then return end
  if (edge or confirm or quick or (game and directional)) and not held and elapsed>=holdUntil then
   local list,kind=getTargets(a,ui,game,w,h)
   if launch then list={};kind="free" end
   if kind~=scope then target=nil;scope=kind;if kind~="aim" and kind~="battle" and kind~="free" and not p.leftstick then moved=false end;repeatDir="" end
   if game and kind=="aim" and p.rightstick and not old.rightstick then road(a,mx,my,w,h);return end
   if game and (kind=="battle" or kind=="aim") and directional then
    local k=ui and ui.key_shortcuts or {}
    if p.dpleft and not old.dpleft then tap(k.pow_1 or "1") end
    if p.dpup and not old.dpup then tap(k.pow_2 or "2") end
    if p.dpright and not old.dpright then tap(k.pow_3 or "3") end
    if p.dpdown and not old.dpdown then tap(is5 and "6" or k.bag or "q") end
    target=nil;moved=true;return
   end
   local current
   if target then for _,v in ipairs(list) do if v.id==target.id then current=v;break end end end
   local initial=not current
   if not current then current=choose(list,kind,mx,my,0,0) end
   if p.leftstick then moved=true;target=nil end
   if not p.leftstick and kind~="aim" and current then
    if quick then
     local direction=(p.rightshoulder and 1 or p.leftshoulder and -1 or 0)
     focus(choose(list,kind,mx,my,direction,0) or current)
    elseif edge then
     if not directional then dx,dy=p.lx,p.ly end
     local signature=(dx>.19 and "R" or dx<-.19 and "L" or "")..(dy>.19 and "D" or dy<-.19 and "U" or "")
     if repeatDir~=signature or (elapsed>=nextMove and kind~="ring") then
      local x,y=current.x,current.y
      if initial and (kind=="ring" or kind=="battle") then x,y=mx,my end
      if kind=="ring" and not directional then
       x,y=0,0;for _,v in ipairs(list) do x=x+v.x/#list;y=y+v.y/#list end
      end
      local v=choose(list,kind,x,y,dx,dy)
      if initial and kind~="ring" and kind~="battle" and kind~="slots" then v=current end
      focus(v or current)
      nextMove=elapsed+(repeatDir==signature and .26 or .46)
      repeatDir=signature
     end
    elseif confirm and not moved then focus(current) end
   end
   if confirm then
    untilNeutral=true;lastClick=elapsed
    if launch and not moved and not target and main.handler.handle_play_button then main.handler:handle_play_button();return end
    if not moved and target and current and not initial then focus(current) end
    if target and not moved and target.tag:find("stageflag5") and target.id.on_click then
     target.id:on_click();holdUntil=elapsed+.36
    else clickTarget() end
    target=nil;scope=nil;repeatDir="";moved=false
    return
   end
  elseif not edge then repeatDir="" end
  if game and not held then
   local k=ui and ui.key_shortcuts or {}
   if p.x and not old.x then tap(k.wave or "w") end
   if p.y and not old.y then tap(is5 and "e" or k.hero_1 or "4") end
   if is5 then
    if p.leftshoulder and not old.leftshoulder then tap("4");target=nil;moved=true end
    if p.rightshoulder and not old.rightshoulder then tap("5");target=nil;moved=true end
   end
  end
  if (p.leftstick or scope=="free" or scope=="aim" or held or (stick>0 and stick<=.19 and not target and moved)) and stick>.004 then
   local speed=h*(p.leftstick and .49 or .94)
   fx=fx+p.lx*speed*dt;fy=fy+p.ly*speed*dt
   local q,r=math.floor(fx+.5),math.floor(fy+.5)
   fx=fx-q;fy=fy-r
   if q~=0 or r~=0 then point(mx+q,my+r);target=nil;moved=true;px,py=love.mouse.getPosition() end
  end
  if look and scope~="ring" and scope~="modal" and scope~="dialog" then pan(a,p,dt);target=nil;moved=false end
  local scrollVal=p.rt-p.lt
  if not game and not (a and a.item_name=="map") then scrollVal=-p.ry end
  local sign=scrollVal>.42 and 1 or scrollVal<-.42 and -1 or 0
  if sign~=0 and (repeatSign~=sign or elapsed>=repeatAt) then
   love.wheelmoved(0,sign)
   repeatAt=elapsed+(repeatSign==sign and .16 or .38)
  end
  repeatSign=sign
 end
 if is5 then
  love.gamepadpressed=function()end
  love.gamepadreleased=function()end
  love.gamepadaxis=function()end
 end
 love.update=function(dt,...)
  local ism=is5 and package.loaded["klove.input_state_machine"]
  local axes
  if ism and type(ism)=="table" then axes=ism.proc_axes;ism.proc_axes=function()end end
  local oldFocus
  if showing and elapsed-lastPad<2.2 then
   oldFocus=love.window.hasMouseFocus;love.window.hasMouseFocus=function()return false end
  end
  beforeUpdate(dt,...)
  if oldFocus then love.window.hasMouseFocus=oldFocus end
  if axes then ism.proc_axes=axes end
  controller(dt)
 end
 local font,large,attempt
 local function makeFonts()
  if attempt then return end
  attempt=true
  local file=io.open((os.getenv("WINDIR") or "C:/Windows").."/Fonts/simhei.ttf","rb")
  if not file then return end
  local data=love.filesystem.newFileData(file:read("*a"),"simhei.ttf")
  file:close()
  font=love.graphics.newFont(data,19)
  large=love.graphics.newFont(data,25)
 end
 local lg=love.graphics
 local unit=love.getVersion()>=11 and 1/255 or 1
 local function rgb(r,g,b,a) lg.setColor(r*unit,g*unit,b*unit,(a or 255)*unit) end
 local function glyph(x,y,k,r)
  local t=({a={104,217,157},b={255,116,113},x={102,188,255},y={255,210,96}})[k]
  if ps then t=({a={130,198,255},b={255,140,136},x={249,168,218},y={123,239,213}})[k] end
  rgb(14,26,40,248);lg.circle("fill",x,y,r+2)
  rgb(t[1],t[2],t[3]);lg.setLineWidth(2)
  if not ps then
   lg.circle("fill",x,y,r);rgb(12,23,34);local c=k:upper();lg.print(c,x-font:getWidth(c)/2,y-font:getHeight()/2)
  else
   local l=r*.58
   if k=="a" then lg.line(x-l,y-l,x+l,y+l);lg.line(x+l,y-l,x-l,y+l)
   elseif k=="b" then lg.circle("line",x,y,r*.72)
   elseif k=="x" then lg.rectangle("line",x-l,y-l,2*l,2*l)
   else lg.polygon("line",x,y-r*.75,x+r*.77,y+l,x-r*.77,y+l) end
  end
 end
 local function overlay()
  if not pad or not love.window.hasFocus() or not (help or (showing and elapsed-lastPad<14)) then return end
  if not attempt then pcall(makeFonts) end
  if not font or not large then return end
  local w,h=lg.getDimensions()
  local z=math.min(w/650,h/590,math.max(1,h/820))
  local akey,bkey,xkey,ykey=ps and "×" or "A",ps and "○" or "B",ps and "□" or "X",ps and "△" or "Y"
  local kind=ps and "DualSense" or "Xbox"
  lg.push("all");lg.origin();lg.setScissor();lg.setShader()
  if help then
   local rows
   if is5 then
    rows={{akey.." / "..bkey,"确认 / 返回"},{ps and "OPTIONS" or "START","选项或暂停"},{"方向键 左 上 右","技能 1 / 2 / 3"},{ps and "L1 / R1" or "LB / RB","选择第一 / 第二英雄"},{xkey,"提前出兵"},{"按住 L3","自由瞄准"},{"右摇杆上下","移动战斗镜头、世界地图"},{ps and "L2 / R2" or "LT / RT","缩小 / 放大"},{"R3","就近选塔 / 瞄准时贴近道路"},{ps and "CREATE" or "BACK","关闭说明"}}
   else
    rows={{"左摇杆 / 按住 L3","逐项选择 / 自由瞄准"},{akey.." / "..bkey,"点击或拖动 / 取消或返回"},{ps and "OPTIONS" or "START","启动游戏、暂停或继续"},{xkey.." / "..ykey,"提前出兵 / 选择英雄"},{"方向键 左 上 右","技能 1 / 2 / 3"},{"方向键 下","背包（支持的关卡）"},{ps and "L1 / R1" or "LB / RB","吸附左侧 / 右侧塔位"},{"R3","就近选塔 / 瞄准时贴近道路"},{"右摇杆上下","移动镜头或滚动列表"},{ps and "L2 / R2" or "LT / RT","缩小 / 放大战斗或地图"},{ps and "CREATE" or "BACK","关闭说明（不暂停战斗）"}}
   end
   local hh=84+#rows*36
   lg.translate((w-584*z)/2,(h-hh*z)/2);lg.scale(z,z)
   rgb(13,21,32,245);lg.rectangle("fill",0,0,584,hh,14,14)
   rgb(250,202,109);lg.setFont(large);lg.print(kind.."   手柄操作",25,18)
   lg.setFont(font)
   for n,row in ipairs(rows) do
    local y=66+(n-1)*36
    rgb(117,214,241);lg.print(row[1],26,y)
    rgb(245,246,249);lg.print(row[2],234,y)
   end
  else
   lg.setFont(font)
   if target and elapsed-focusTime<8 then
    local xx,yy=target.x,target.y
    lg.setLineWidth(5*z);rgb(10,23,33,220);lg.circle("line",xx,yy,26*z)
    lg.setLineWidth(2.5*z);rgb(255,218,91);lg.circle("line",xx,yy,26*z)
   end
   if not target and (scope=="aim" or moved) and px>0 and py>0 then
    lg.setLineWidth(4*z);rgb(12,24,32,225);lg.circle("line",px,py,11*z)
    lg.setLineWidth(2*z);rgb(113,239,255);lg.circle("line",px,py,11*z)
   end
   local fight=screen and screen==rawget(_G,"game") and scope~="modal" and scope~="ring"
   local ww=fight and 392 or 236
   local ratio=math.min(z,w/(ww+15))
   lg.translate((w-ww*ratio)/2,(target and target.y<80*ratio) and (h-42*ratio) or 7*ratio);lg.scale(ratio,ratio)
   rgb(12,20,32,214);lg.rectangle("fill",0,0,ww,35,9,9)
   glyph(20,17,"a",12);rgb(230,240,245);lg.print("确认",40,8)
   glyph(100,17,"b",12);rgb(230,240,245);lg.print("返回",120,8)
   if fight then
    glyph(180,17,"x",12);rgb(230,240,245);lg.print("出兵",200,8)
    glyph(262,17,"y",12);rgb(230,240,245);lg.print(is5 and "提示" or "英雄",282,8)
   end
   rgb(249,211,131);lg.print(ps and "PS" or "Xbox",ww-51,8)
  end
  lg.pop()
 end
 love.draw=function(...)
  beforeDraw(...)
  overlay()
 end
end
