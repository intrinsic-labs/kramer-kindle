-- Neovim for the Kindle: a 62x24 black-and-white e-ink terminal that redraws
-- slowly. Few repaints, no colour, no blinking, and a file tree to browse with.
vim.g.mapleader = " "
vim.g.loaded_netrw = 1          -- nvim-tree replaces netrw
vim.g.loaded_netrwPlugin = 1

require("options")
require("keymaps")
require("filetree")
vim.cmd.colorscheme("eink")
