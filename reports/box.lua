-- Turns the ".try-it" and ".takeaway" boxes into LaTeX boxes for the PDF. The HTML version is styled in report.scss.
function Div(el)
  if not quarto.doc.is_format("latex") then return nil end
  for _, name in ipairs({ "tryit", "takeaway", "finetext" }) do
    if el.classes:includes(name) then
      el.content:insert(1, pandoc.RawBlock("latex", "\\begin{" .. name .. "}"))
      el.content:insert(pandoc.RawBlock("latex", "\\end{" .. name .. "}"))
      return el.content
    end
  end
end
