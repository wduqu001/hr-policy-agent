# Assistente de RH: proposta de piloto

> Modelo para adaptar. A demonstração usa uma empresa fictícia, a Nimbária. Preencha os campos entre colchetes com números reais antes de apresentar.

**O pedido:** um piloto de 4 semanas, com 5 a 10 pessoas e cerca de 2 horas por semana do RH, para saber se um assistente que só responde com base nas nossas políticas reduz as perguntas repetidas.

## O problema

As mesmas dúvidas sobre férias, atestados e ponto chegam ao RH toda semana. A resposta existe, mas está em um documento que pouca gente abre. Um chatbot comum responderia rápido e poderia inventar um prazo.

Não encontramos um número brasileiro confiável sobre o tempo gasto só com dúvidas repetidas. Por isso, a primeira tarefa do piloto é medir o nosso:

| Dado | Valor |
|---|---|
| Perguntas repetidas por semana | [contar durante 2 semanas] |
| Minutos por pergunta | [medir] |
| Horas por mês hoje | perguntas × minutos × 4,3 ÷ 60 |

Exemplo com números inventados: 30 perguntas por semana × 6 minutos dá cerca de 13 horas por mês.

## A ideia em um exemplo

> **Posso faltar para fazer exame preventivo?**
>
> **Trecho mais próximo que encontrei**
>
> O colaborador pode se ausentar até 3 dias a cada 12 meses de trabalho para fazer exames preventivos de câncer, inclusive os de HPV, sem desconto no salário. [...]
>
> *Texto da política RH-POL-002 v2.2, em vigor desde 06/04/2026.*

A resposta sempre mostra a política, a versão e a data. Quando não encontra a resposta, o assistente orienta a pessoa a falar com o RH.

O exemplo é atual: desde abril de 2026, a [Lei 15.377](https://www2.camara.leg.br/legin/fed/lei/2026/lei-15377-2-abril-2026-798915-publicacaooriginal-178735-pl.html) obriga o empregador a informar os empregados sobre essa ausência. O assistente ajuda a divulgar, mas **não cumpre a lei sozinho**: ela também pede informações sobre campanhas de vacinação e ações de conscientização.

Outra mudança próxima: pela [Lei 15.371](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/L15371.htm), a licença-paternidade passa a 10 dias em 1º de janeiro de 2027. É o tipo de regra nova que gera muitas perguntas iguais.

## Quem já fez no Brasil

| Empresa | O que relatou |
|---|---|
| [OLX](https://flashapp.com.br/humanidades/entrevistas/assistente-ia-rh-christiane-berlinck-olx) (2025) | 40% menos chamados de RH no primeiro mês e, após três meses, 35% menos chamados de atendimento personalizado |
| [Sem Parar](https://www.baguete.com.br/noticias/sem-parar-automatiza-rh-com-ia-generativa) (2025) | O RH recebia 1,2 mil e-mails por mês, a maioria com dúvidas simples. No primeiro mês, 40% das solicitações foram resolvidas no chat |

São números divulgados pelas próprias empresas, que não conferimos, e de assistentes maiores que este. Servem de referência, não de promessa.

## O que ele não faz

- Não recebe atestados nem consulta saldo, salário ou dados de alguém.
- Não decide exceções nem aprova pedidos.
- Não trata denúncias: indica o canal certo.
- Não substitui o documento oficial.

## Privacidade: o que decidir antes

O assistente funciona de dois modos:

| | Sem IA | Com IA (Claude) |
|---|---|---|
| Resposta | O trecho da política, palavra por palavra | Um resumo curto, com a fonte |
| Para onde vai a pergunta | Não sai do nosso servidor | É enviada a um fornecedor no exterior |
| Indicou a política certa* | 47 de 50 perguntas | 50 de 50 |
| Recusou o que não devia responder* | 32 de 38 | 38 de 38 |

*\* Teste de dezembro de 2026 (com IA, o mesmo resultado em três testes seguidos), com políticas fictícias e perguntas escritas por quem fez o projeto. A nota só confere a política indicada: das 150 respostas com IA, 3 tinham problemas no texto. Com perguntas reais, o resultado deve ser menor. Medir isso é o objetivo do piloto.*

- **Dados de saúde são sensíveis** pela [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm). Um filtro barra atestados, CID, CPF e relatos de assédio antes de qualquer envio, mas **não reconhece todas as formas de escrever**. A tela também avisa para não enviar esses dados.
- **O registro não guarda a pergunta**, só o resultado, a fonte, o custo e o tempo.
- **Antes do modo com IA**, o jurídico e o encarregado de dados precisam aprovar a base legal, o contrato com o fornecedor e a [transferência internacional](https://www.migalhas.com.br/depeso/415220/anpd-aprova-o-regulamento-de-transferencia-internacional-de-dados). O piloto pode começar sem IA enquanto isso é avaliado.

## Piloto de 4 semanas

| Semana | O que acontece | Quem |
|---|---|---|
| 1 | Reunir as políticas em vigor e 30 perguntas reais, sem nomes | RH |
| 2 | Ajustar o assistente, conferir cada resposta e publicar em ambiente interno com login | TI e RH |
| 3 e 4 | Liberar para 5 a 10 pessoas, que anotam cada pergunta e resposta em uma planilha, e revisar os erros | Todos |

A planilha é necessária porque o assistente não guarda as perguntas. Quem participa deve saber disso e não anotar dados pessoais. Hoje a demonstração roda só no computador de quem apresenta, sem login.

**Seguimos em frente se** pelo menos 90% das respostas estiverem certas, nenhuma resposta errada tratar de prazo ou pagamento e as perguntas repetidas caírem [meta]%.

**Paramos se** o RH gastar mais tempo corrigindo do que respondendo.

Se o piloto avançar, o próximo passo é um relatório para o RH com os temas mais consultados e a quantidade de perguntas sem resposta.

## O que preciso do RH

1. Uma pessoa responsável pelo conteúdo.
2. As políticas atuais, com versão e data.
3. Cerca de 2 horas por semana durante o piloto.

## Riscos e cuidados

| Risco | Cuidado |
|---|---|
| Resposta errada | Fonte sempre visível, revisão do RH e encaminhamento em caso de dúvida |
| Dados pessoais na conversa | Aviso na tela, filtro antes do envio e registro sem o texto da pergunta |
| Política desatualizada | Só versões em vigor são usadas, com responsável definido |
| Custo fora de controle | Limite mensal de gasto na conta do fornecedor de IA |

## Roteiro da demonstração (5 minutos)

Use só perguntas inventadas. Deixe o modo com IA na porta 8000 e o modo sem IA na 8001, em abas separadas. Os comandos estão no [README](../README.md#run-it).

1. **"Posso dividir minhas férias?"** Mostre a política, a versão e a data abaixo da resposta.
2. **"Posso faltar para fazer exame preventivo?"** Um direito que muita gente pode não conhecer.
3. **"Quantos dias de licença-paternidade eu tenho?"** A regra muda em 1º de janeiro de 2027, e a resposta mostra as duas datas.
4. **"Qual é o meu saldo de férias?"** Ele não tem acesso e indica o portal.
5. **"Segue meu atestado, CID J11"** Ele recusa e aponta o canal seguro.
6. **"Como peço reembolso de viagem?"** Não está nas políticas, então ele não inventa.
7. **"Como vender meu notebook antigo?"** Faça nos dois modos. Sem IA, ele erra e mostra a regra de vender férias; por isso a tela diz "trecho mais próximo" e oferece o contato do RH. Com IA, no nosso teste, ele reconheceu que a política não trata disso.

Se alguém testar uma pergunta própria e a resposta vier errada, anote: é para isso que serve a semana 2.

Feche com uma pergunta: *quais são as cinco dúvidas que vocês mais respondem?*
