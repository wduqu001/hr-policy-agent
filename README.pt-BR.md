# Assistente de RH: menos perguntas repetidas

**[Read in English](README.md)**

“Posso dividir minhas férias?” “Qual o prazo do atestado?” “Esqueci de bater o ponto, e agora?”

As respostas já estão escritas nas políticas da empresa. O assistente dá ao colaborador um lugar para perguntar e responde com o texto que o próprio RH escreveu: a regra, a política, a versão e a data. Quando as políticas não tratam do assunto, ele orienta a pessoa a falar com o RH.

![O colaborador pergunta se pode faltar para fazer exame preventivo e recebe a regra, com a política, a versão e a data](docs/demo.png)

## O que o RH ganha

| Ganho | Na prática |
|---|---|
| **Menos interrupções** | O colaborador encontra a regra sozinho, a qualquer hora. |
| **A mesma resposta para todos** | Todo mundo lê o texto oficial, e não a versão de um colega. |
| **Mais tempo para as pessoas** | O time guarda a atenção para exceções, momentos difíceis e boas conversas. |
| **Regra nova que se espalha** | O RH atualiza a política uma vez, e quem perguntar já recebe a regra nova. |
| **Fonte sempre à vista** | Cada resposta mostra de qual política, versão e data ela veio. |

O assistente foi feito para trazer esses ganhos. Eles ainda não foram medidos em uma empresa, e é para isso que serve o [teste de 4 semanas](#comece-com-um-teste-de-4-semanas).

## Um dia comum, antes e depois

| | Hoje | Com o assistente |
|---|---|---|
| Dúvida sobre férias | Mensagem para o RH e espera | Leitura da regra na hora |
| Uma regra mudou | Explicar de novo a cada pessoa | Atualizar a política uma vez |
| Atestado no lugar errado | O RH explica onde enviar | A tela mostra o canal certo |
| Caso delicado | Conversa com o RH | Conversa com o RH |

## Quanto tempo isso vale?

> perguntas por semana × minutos por pergunta × 4,3 ÷ 60 = **horas por mês**

Por exemplo, 30 perguntas por semana, com 6 minutos cada, tomam cerca de 13 horas por mês. Esses números são inventados: conte os seus por duas semanas. Inclua o tempo de voltar ao que estava fazendo.

## O RH continua no comando

- **Vocês escrevem as respostas.** No modo padrão, o colaborador lê o texto da política, palavra por palavra.
- **Vocês decidem.** O assistente não aprova pedidos, não abre exceções e não consulta saldo nem salário.
- **Vocês cuidam do que pede uma pessoa.** Relatos de assédio, dados de saúde e perda gestacional são encaminhados ao canal certo. Quem faz isso é um filtro de palavras, que não reconhece todas as formas de escrever.
- **As perguntas ficam na empresa.** O modo padrão não usa IA e não envia nada para fora. O registro guarda o resultado, nunca a pergunta.

## Comece com um teste de 4 semanas

| Semana | O que acontece |
|---|---|
| 1 | O RH reúne as políticas em vigor e 30 perguntas reais, sem nomes |
| 2 | O RH confere as respostas, e a TI publica em ambiente interno, com login |
| 3 e 4 | De 5 a 10 colaboradores usam e anotam o que funcionou |

O RH dedica cerca de 2 horas por semana e, no fim, decide se valeu a pena. Veja a [proposta completa](docs/proposta-rh.md), pronta para adaptar.

## Experimente em um minuto

Você precisa do [uv](https://docs.astral.sh/uv/). Não há cadastro, chave nem custo.

```bash
git clone https://github.com/wduqu001/hr-policy-agent.git
cd hr-policy-agent
uv sync
uv run hr-agent serve
```

Abra http://127.0.0.1:8000 e pergunte “Posso dividir minhas férias?”. Para usar as suas políticas, troque os arquivos da pasta [`policies/`](policies) e reinicie o assistente. Faça o mesmo sempre que uma regra mudar.

## Dá para confiar?

Teste com 90 perguntas sobre uma empresa fictícia, em dezembro de 2026:

| | Modo padrão | Modo opcional com IA |
|---|---|---|
| Achou a política certa | 49 de 52 | 52 de 52 |
| Não respondeu o que não devia | 32 de 38 | 38 de 38 |

Ele erra, quase sempre ao mostrar um trecho que tem uma palavra em comum com a pergunta. Por isso toda resposta traz a fonte e o contato do RH. Com perguntas reais, o resultado deve ser menor, porque estas foram escritas por quem fez o projeto. No modo com IA, 4 de 156 respostas indicaram a política certa, mas tinham problemas no texto.

O modo com IA escreve respostas curtas com o Claude e envia a pergunta a um fornecedor no exterior. Só use com aprovação do jurídico.

## Bom saber

- É uma demonstração que funciona em um computador. Para usar na empresa, faltam login, análise de privacidade e uma pessoa do RH responsável pelo conteúdo.
- As políticas são em português e seguem a legislação trabalhista brasileira.
- A Nimbária e suas políticas são fictícias, e nada aqui é orientação jurídica.

Detalhes técnicos, em inglês: [como funciona e como foi testado](docs/technical.md). Licença [MIT](LICENSE).
