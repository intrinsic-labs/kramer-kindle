local o = vim.opt

-- Display: every repaint costs an e-ink refresh.
o.termguicolors = false
o.guicursor = "a:block-blinkon0"
o.lazyredraw = true
o.cursorline = false
o.showcmd = false
o.ruler = false
o.signcolumn = "no"
o.fillchars = { vert = "|", eob = " " }
o.laststatus = 2
o.statusline = " %f %m%r%=%l:%c  %P "
o.scrolloff = 3
o.mouse = ""

-- Line numbers: relative, in the narrowest column that fits.
o.number = true
o.relativenumber = true
o.numberwidth = 3

-- Long lines wrap at word boundaries; 62 columns is not much.
o.wrap = true
o.linebreak = true
o.breakindent = true

-- Editing.
o.expandtab = true
o.shiftwidth = 2
o.tabstop = 2
o.smartindent = true
o.ignorecase = true
o.smartcase = true
o.splitright = true
o.splitbelow = true
o.swapfile = false
o.undofile = true
o.updatetime = 2000
