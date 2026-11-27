-- File browser: nvim-tree with ASCII markers (the terminal font has no icon
-- glyphs). It takes the whole window when Neovim starts on a directory or with
-- no file, and closes when a file is opened so the text gets all 62 columns.
local ok, tree = pcall(require, "nvim-tree")
if not ok then return end

tree.setup({
  hijack_cursor = true,
  sync_root_with_cwd = true,
  view = { width = 28 },
  git = { enable = false },
  filesystem_watchers = { enable = false },
  actions = { open_file = { quit_on_open = true } },
  renderer = {
    root_folder_label = ":~",
    indent_markers = { enable = true },
    icons = {
      show = { file = false, folder = false, git = false, folder_arrow = true },
      glyphs = { folder = { arrow_closed = "+", arrow_open = "-" } },
    },
  },
})

local api = require("nvim-tree.api")
local map = vim.keymap.set
map("n", "<leader>e", api.tree.toggle, { desc = "File tree on/off" })
map("n", "<leader>f", function() api.tree.find_file({ open = true, focus = true }) end,
  { desc = "Show current file in tree" })
map("n", "-", function() api.tree.open({ find_file = true }) end,
  { desc = "Open the file tree" })

-- `nvim` or `nvim <dir>` starts in the browser.
vim.api.nvim_create_autocmd("VimEnter", {
  callback = function(data)
    local is_dir = vim.fn.isdirectory(data.file) == 1
    if is_dir then vim.cmd.cd(data.file) end
    if is_dir or (data.file == "" and vim.bo.buftype == "") then
      api.tree.open({ current_window = true })
    end
  end,
})
