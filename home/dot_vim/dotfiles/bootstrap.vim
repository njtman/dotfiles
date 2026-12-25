" Make Vim more useful.  This should always be your first line.
set nocompatible

let s:root = expand("<sfile>:p:h")
let &runtimepath = escape(s:root, ' ,\') . "," . &runtimepath
function! Dot(path)
  return s:root . '/' . a:path
endfunction

" Load all configuration modules.
for file in glob(Dot('modules/*.vim'), 0, 1)
  execute 'source' fnameescape(file)
endfor


" Basic options
set ruler
set autoindent
set visualbell

" Show line numbers
set number

" Set default two space width
set shiftwidth=2

autocmd FileType html setlocal shiftwidth=2 tabstop=2

autocmd FileType javascript setlocal shiftwidth=2 tabstop=2
autocmd FileType java setlocal shiftwidth=4 tabstop=4
autocmd FileType swift setlocal shiftwidth=4 tabstop=4
autocmd FileType xml setlocal shiftwidth=4 tabstop=4

set expandtab

autocmd FileType markdown set spell
autocmd FileType text set spell
set nowrap

set ignorecase

set mouse=a

" Fix status bar highlighting due to default changes introduced in nvim 0.10
highlight StatusLine gui=NONE cterm=NONE
highlight StatusLineNC gui=NONE cterm=NONE

set cursorline
set colorcolumn=100
if filereadable(expand('~/.vimrc_local'))
  source ~/.vimrc_local
endif
