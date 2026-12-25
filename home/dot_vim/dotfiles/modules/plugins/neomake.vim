if !empty(globpath(&runtimepath, 'autoload/neomake/configure.vim'))
  call neomake#configure#automake('rw', 1000)
endif
let g:neomake_open_list = 2
