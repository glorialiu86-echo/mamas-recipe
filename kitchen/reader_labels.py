"""Reader controls and the site's closing line."""

LABELS = """
Come for the recipes. Stay for the love.|Ven por las recetas. Quédate por el cariño.|Vieni per le ricette. Resta per l’amore.|On vient pour les recettes. On reste pour l’amour.|レシピを探しに来て、家族の愛に心ひかれる。|Venha pelas receitas. Fique pelo carinho.|Komm wegen der Rezepte. Bleib wegen der Liebe.|레시피를 찾아왔다가 가족의 사랑에 머물게 돼요.
Reading language|Idioma de lectura|Lingua di lettura|Langue de lecture|読む言語|Idioma de leitura|Lesesprache|읽기 언어
Match the site language|Usar el idioma del sitio|Usa la lingua del sito|Comme le site|サイトの言語に合わせる|Usar o idioma do site|Wie die Website|사이트 언어와 동일
No translation in your language yet|Aún no hay traducción a tu idioma|La traduzione nella tua lingua non è ancora disponibile|Pas encore de traduction dans votre langue|ご希望の言語の翻訳はまだありません|Ainda não há tradução no seu idioma|Noch keine Übersetzung|아직 선택한 언어로 된 번역이 없어요
Copy AI translation prompt|Copiar instrucciones para traducir con IA|Copia la richiesta di traduzione per l’IA|Copier la consigne de traduction pour l’IA|AI 翻訳用の指示をコピー|Copiar instruções para traduzir com IA|KI-Übersetzungsanfrage kopieren|AI 번역 요청 복사
What went into the dish?|¿Qué lleva el plato?|Quali ingredienti ci vanno?|Quels ingrédients faut-il ?|何を入れましたか？|O que vai no prato?|Was kommt ins Gericht?|무엇을 넣었나요?
＋ Another ingredient|＋ Otro ingrediente|＋ Altro ingrediente|＋ Un ingrédient|＋ 食材を追加|＋ Outro ingrediente|＋ Weitere Zutat|＋ 재료 추가
Limit ingredients to 5000 characters|Máximo 5000 caracteres en los ingredientes|Massimo 5000 caratteri per gli ingredienti|Ingrédients limités à 5000 caractères|食材は合計5000文字以内で入力してください|Até 5000 caracteres nos ingredientes|Zutaten auf 5000 Zeichen begrenzen|재료는 총 5000자까지 적을 수 있어요
Ingredient|Ingrediente|Ingrediente|Ingrédient|食材|Ingrediente|Zutat|재료
Amount or words|Cantidad o palabras exactas|Quantità o parole esatte|Quantité ou mots exacts|分量か家族の言葉|Quantidade ou palavras exatas|Menge oder Wortlaut|분량 또는 가족의 표현
Omit vertical bars|No uses barras verticales|Non usare barre verticali|Évitez les barres verticales|縦線は使えません|Não use barras verticais|Keine senkrechten Striche verwenden|세로줄은 빼 주세요
Remove row|Eliminar fila|Elimina riga|Supprimer la ligne|行を削除|Remover linha|Zeile entfernen|행 삭제
Family wording and reference|Palabras de la familia y cantidad de referencia|Parole di famiglia e quantità di riferimento|Mots de la famille et quantité de référence|家族の言葉と参考量|Palavras da família e quantidade de referência|Familienwortlaut und Richtwert|가족의 표현과 참고량
Original words|Palabras exactas|Parole esatte|Mots exacts|元の言葉|Palavras exatas|Originalwortlaut|원래 표현
Reference source|Origen de la cantidad|Origine della quantità|Source de la quantité|参考量の根拠|Origem da quantidade|Quelle des Richtwerts|참고량의 출처
No reference|Sin referencia|Senza riferimento|Sans référence|参考量なし|Sem referência|Kein Richtwert|참고량 없음
≈ AI estimate|≈ Estimación de IA|≈ Stima dell’IA|≈ Estimation de l’IA|≈ AI の推定|≈ Estimativa da IA|≈ KI-Schätzung|≈ AI 추정치
Language spoken|Idioma hablado|Lingua parlata|Langue parlée|話した言語|Idioma falado|Gesprochene Sprache|사용한 언어
Other · enter code|Otro · escribe el código|Altra · inserisci il codice|Autre · saisir le code|その他 · コードを入力|Outro · digite o código|Andere · Code eingeben|기타 · 코드 입력
What language did they speak?|¿En qué idioma te lo contaron?|In che lingua ti hanno raccontato la ricetta?|Dans quelle langue vous a-t-on raconté la recette ?|何語で教えてくれましたか？|Em que idioma contaram a receita?|In welcher Sprache wurde das Rezept erzählt?|어떤 언어로 말씀하셨나요?
Language code|Código de idioma|Codice lingua|Code de langue|言語コード|Código do idioma|Sprachcode|언어 코드
"""
