"Remap arrow keys to navigating around window splits
nnoremap <Right> <C-w>l
nnoremap <Left> <C-w>h
nnoremap <Up> <C-w>k
nnoremap <Down> <C-w>j

" Easy escape.
inoremap jk <esc>
inoremap kj <esc>

" Set Leader
let mapleader="\<Space>"

function! s:PreviewMarkdown() abort
  let filename = expand('%:p')
  if !filereadable(filename)
    echoerr 'Save this Markdown file before previewing it.'
    return
  endif
  let output = system('mdpreview -- ' . shellescape(filename))
  if v:shell_error
    echoerr trim(output)
  endif
endfunction

autocmd FileType markdown nnoremap <buffer> <Leader>r <Cmd>call <SID>PreviewMarkdown()<CR>

autocmd FileType * noremap <buffer> <Leader>s :set spell<cr>
