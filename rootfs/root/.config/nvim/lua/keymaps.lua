local map = vim.keymap.set

map("n", "<leader>w", "<cmd>write<cr>", { desc = "Save" })
map("n", "<leader>q", "<cmd>quit<cr>", { desc = "Quit window" })
map("n", "<Esc>", "<cmd>nohlsearch<cr>", { desc = "Clear search highlight" })
map("n", "<leader>l", "<cmd>redraw!<cr>", { desc = "Full redraw (clears e-ink ghosting)" })

-- Windows and buffers.
map("n", "<leader>v", "<cmd>vsplit<cr>", { desc = "Split side by side" })
map("n", "<leader>s", "<cmd>split<cr>", { desc = "Split top and bottom" })
map("n", "<leader><tab>", "<C-w>w", { desc = "Next window" })
map("n", "<leader>b", "<cmd>ls<cr>:buffer ", { desc = "Pick a buffer" })
map("n", "<leader>n", "<cmd>bnext<cr>", { desc = "Next buffer" })
map("n", "<leader>p", "<cmd>bprevious<cr>", { desc = "Previous buffer" })

-- <leader>? lists these mappings.
map("n", "<leader>?", function()
  local lines = { "Leader is Space", "" }
  for _, m in ipairs(vim.api.nvim_get_keymap("n")) do
    if m.desc and m.lhs:sub(1, 1) == " " then
      table.insert(lines, string.format("  Space %-6s %s", m.lhs:sub(2), m.desc))
    end
  end
  table.sort(lines, function(a, b) return a < b end)
  vim.api.nvim_echo({ { table.concat(lines, "\n") } }, false, {})
end, { desc = "Show these shortcuts" })
