"""Os testes pulam a corrida da abertura, que tem um bloco próprio (test_regressoes.abertura).
Quem informa reduced_motion em new_context está testando a abertura e continua vendo a animação.
O tour da primeira vez também não abre sozinho; ver test_regressoes.tour.
Os temas de datas ficam desligados, para o resultado não depender do dia; ver test_regressoes.datas."""
from playwright.sync_api import Browser

_novo = Browser.new_context


def _new_context(self, **op):
    c = _novo(self, **op)
    if 'reduced_motion' not in op:
        c.add_init_script("try{sessionStorage.setItem('ab95','1')}catch{}")
    c.add_init_script("try{sessionStorage.setItem('tour170','1')}catch{}")
    c.add_init_script("try{if(!sessionStorage.getItem('datas380'))sessionStorage.setItem('datas380','0')}catch{}")
    return c


Browser.new_context = _new_context
