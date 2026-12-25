" Initialise vim-plug
let g:airline_powerline_fonts = 1
let s:plugged = has('nvim') ? stdpath('data') . '/plugged' : expand('~/.vim/plugged')
call plug#begin(s:plugged)

" Load plugin list for vim-plug to manage.
execute 'source' fnameescape(Dot('plugin-list.vim'))

" Lock in the plugin list.
call plug#end()

" Load all the plugin configuration files.
for file in glob(Dot('modules/plugins/*.vim'), 0, 1)
  exec 'source' fnameescape(file)
endfor
