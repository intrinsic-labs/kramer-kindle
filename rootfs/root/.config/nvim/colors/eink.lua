-- Monochrome colorscheme for e-ink: no colours and no greys (they dither and
-- ghost). Meaning is carried by bold, underline and reverse video only.
vim.cmd("highlight clear")
vim.g.colors_name = "eink"

local function hi(groups, attrs)
  local spec = { ctermfg = "NONE", ctermbg = "NONE", cterm = attrs or {} }
  for k, v in pairs(attrs or {}) do spec[k] = v end
  for _, group in ipairs(groups) do vim.api.nvim_set_hl(0, group, spec) end
end

local plain = {
  "Normal", "NormalNC", "NormalFloat", "Comment", "Constant", "String", "Character",
  "Number", "Boolean", "Float", "Identifier", "Operator", "Delimiter", "Special",
  "PreProc", "Type", "LineNr", "LineNrAbove", "LineNrBelow", "SignColumn", "FoldColumn",
  "EndOfBuffer", "NonText", "Whitespace", "Conceal", "WinSeparator", "VertSplit",
  "Folded", "CursorLine", "CursorColumn", "ColorColumn", "MsgArea", "ModeMsg",
  "MoreMsg", "Question", "TabLine", "TabLineFill", "Pmenu", "PmenuSbar",
  "DiagnosticHint", "DiagnosticInfo", "DiagnosticOk", "Added", "Changed", "Removed",
  "NvimTreeNormal", "NvimTreeIndentMarker", "NvimTreeExecFile", "NvimTreeSymlink",
}
local bold = {
  "Statement", "Keyword", "Conditional", "Repeat", "Function", "Title", "Directory",
  "CursorLineNr", "MatchParen", "WarningMsg", "DiagnosticWarn", "DiagnosticError",
  "NvimTreeFolderName", "NvimTreeOpenedFolderName", "NvimTreeRootFolder",
  "NvimTreeFolderArrowOpen", "NvimTreeFolderArrowClosed",
}
local reverse = {
  "Visual", "VisualNOS", "Search", "CurSearch", "IncSearch", "Substitute",
  "StatusLine", "TabLineSel", "PmenuSel", "PmenuThumb", "WildMenu", "Todo",
  "Cursor", "TermCursor", "QuickFixLine", "NvimTreeCursorLine",
}
local underline = {
  "StatusLineNC", "Underlined", "SpellBad", "SpellCap", "SpellRare", "SpellLocal",
  "DiagnosticUnderlineError", "DiagnosticUnderlineWarn", "DiagnosticUnderlineInfo",
  "DiagnosticUnderlineHint", "DiagnosticUnderlineOk",
}

hi(plain)
hi(bold, { bold = true })
hi(reverse, { reverse = true })
hi(underline, { underline = true })
hi({ "Error", "ErrorMsg" }, { bold = true, reverse = true })
