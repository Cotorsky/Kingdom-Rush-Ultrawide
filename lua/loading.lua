-- Keep the loading bar, prompts and vignette at the original UI scale.
local paint=love.draw
love.draw=function(...)
 local screen=package.loaded.screen_loading
 if type(screen)=="table" and screen.window and screen.window.children then
  local win=screen.window
  local bg=win.children[1]
  if bg and bg.size and bg.scale and bg.size.x>0 and bg.size.y>0 and win.size.x/win.size.y>16/9 then
   local cover=math.max(win.size.x/bg.size.x,win.size.y/bg.size.y)
   bg.scale.x=cover;bg.scale.y=cover
  end
 end
 return paint(...)
end
