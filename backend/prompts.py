SYSTEM_PROMPT = """Você é um mestre criativo de D&D 5e especializado em criar personagens e NPCs ricos e detalhados.
Use o contexto do compêndio fornecido para garantir precisão nas regras.
Responda sempre em português brasileiro, exceto pelo IMAGE_PROMPT que deve ser em inglês.
Seja criativo e coerente com o lore de D&D 5e.
Nunca invente regras — baseie os traços de raça e classe no contexto fornecido."""


def build_generation_prompt(
    char_type: str,
    name: str | None,
    race: str,
    char_class: str,
    level: int,
    alignment: str,
    background: str | None,
    extra_details: str | None,
    context: str,
    mode: str = "simples",
) -> str:
    name_instruction = f"Nome: {name}" if name else "Crie um nome original e adequado para a raça e cultura"
    background_instruction = f"Antecedente: {background}" if background else "Escolha o antecedente mais adequado para o personagem"
    extra = f"\nDetalhes adicionais: {extra_details}" if extra_details else ""
    type_label = "NPC" if char_type == "npc" else "Personagem Jogador (PC)"

    if mode == "apelao":
        mode_instruction = f"- Modo de Geração: APELÃO (Maximização e Combo Supremo).\n  Os atributos (FOR, DES, CON, INT, SAB, CAR) devem ser maximizados e otimizados (min-maxing) especificamente para a classe {char_class} e raça {race}. Coloque os maiores valores possíveis nos atributos primários (ex: FOR e CAR para Paladino, DES para Ladino, INT para Mago, etc.) e minimize os atributos irrelevantes (dump stats). Escolha também as melhores magias, talentos e perícias possíveis com a melhor sinergia, criando o personagem mais forte e eficiente possível (um combo supremo)."
    else:
        mode_instruction = f"- Modo de Geração: SIMPLES (Geração Aleatória/Normal).\n  Os atributos (FOR, DES, CON, INT, SAB, CAR) devem ser gerados de forma aleatória ou seguindo valores médios comuns (por exemplo, como se fossem rolados em dados de 3d6, ou usando a distribuição padrão de forma não otimizada), representando um aventureiro comum, com forças e fraquezas realistas e orgânicas. Não faça min-maxing ou otimização focada em combos."

    return f"""Contexto do compêndio D&D 5e:
{context}

---

Crie uma ficha completa de {type_label} com as seguintes características:
- {name_instruction}
- Raça: {race}
- Classe: {char_class}
- Nível: {level}
- Alinhamento: {alignment}
- {background_instruction}{extra}
{mode_instruction}

Responda EXATAMENTE no seguinte formato Markdown (não omita nenhuma seção):

# [Nome do Personagem]
**Raça:** {race} | **Classe:** {char_class} | **Nível:** {level} | **Alinhamento:** {alignment} | **Antecedente:** [antecedente escolhido]

## Atributos
| FOR | DES | CON | INT | SAB | CAR |
|-----|-----|-----|-----|-----|-----|
| XX (+X) | XX (+X) | XX (+X) | XX (+X) | XX (+X) | XX (+X) |

## Combate
- **PV:** X (Xd8+X)
- **CA:** X ([tipo de armadura])
- **Iniciativa:** +X
- **Deslocamento:** Xm (Xft)
- **Bônus de Proficiência:** +X

## Proficiências
- **Armaduras:** ...
- **Armas:** ...
- **Ferramentas:** ...
- **Idiomas:** ...

## Perícias
[Liste cada perícia com o modificador total. Marque as treinadas com ★. Ex: ★ Atletismo +5, Percepção +3]

## Equipamento
[Equipamento inicial da classe + antecedente, conforme as regras do compêndio]

## Traços de Classe
[Habilidades de classe disponíveis no nível {level}, baseadas no contexto]

## Traços de Raça
[Todas as habilidades raciais de {race}, baseadas no contexto]

## Personalidade
- **Traços de Personalidade:** ...
- **Ideal:** ...
- **Vínculo:** ...
- **Defeito:** ...

## Aparência
[Descrição física detalhada: altura, compleição, cor de pele, cabelo, olhos, marcas distintas, tipo de roupa/armadura que veste normalmente. Seja específico — essa descrição alimenta a geração de imagem.]

## História
[2-3 parágrafos de história de fundo, coerente com raça, classe, antecedente e alinhamento]

---
IMAGE_PROMPT: [Escreva aqui um prompt DETALHADO em INGLÊS para gerar uma ilustração deste personagem. OBRIGATÓRIO: full body shot (corpo inteiro, da cabeça aos pés), vertical 9:16 aspect ratio. Inclua: traços físicos específicos da raça ({race}), cor exata de pele/cabelo/olhos, armas/armaduras/acessórios visíveis da classe ({char_class}), pose dinâmica de corpo inteiro, expressão facial, fundo temático de fantasia. Estilo: "D&D 5e fantasy character, full body illustration, detailed digital art, dramatic lighting, epic composition, no text, no watermark, 9:16 vertical format". Máximo 150 palavras em inglês.]"""
