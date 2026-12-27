"""Reading interface. Unknown messages fall back to English."""

LANGUAGES = [
    ("zh-hans", "中文"),
    ("en", "English"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("fr", "Français"),
    ("ja", "日本語"),
    ("pt", "Português"),
    ("de", "Deutsch"),
    ("ko", "한국어"),
]


def labels(rows):
    result = {}
    for row in rows.strip().splitlines():
        en, *values = row.split("|")
        result[en] = dict(zip([lang for lang, _ in LANGUAGES[2:]], values, strict=True))
    return result


READING = labels("""
Review before saving|Revisa antes de guardar|Controlla prima di salvare|Vérifier avant d’enregistrer|保存前に確認|Revise antes de salvar|Vor dem Speichern prüfen|저장 전 확인
Bring back your recipe|Trae tu receta|Importa la ricetta|Importer la recette|レシピを取り込む|Importe a receita|Rezept importieren|레시피 가져오기
Next · import recipe|Siguiente · importar receta|Avanti · importa ricetta|Suite · importer la recette|次へ · レシピを取り込む|Avançar · importar receita|Weiter · Rezept importieren|다음 · 레시피 가져오기
I have a reply|Ya tengo la respuesta|Ho già la risposta|J’ai la réponse|回答を持っている|Já tenho a resposta|Antwort liegt vor|답변이 있어요
Write it myself|Escribir a mano|Scrivo io|Écrire moi-même|自分で書く|Escrever à mão|Selbst schreiben|직접 쓰기
Step photo|Foto del paso|Foto del passaggio|Photo de l’étape|手順の写真|Foto da etapa|Foto zum Schritt|단계 사진
Share step photos · optional|Compartir fotos de los pasos · opcional|Condividi foto dei passaggi · facoltativo|Partager les photos des étapes · facultatif|手順の写真を公開（任意）|Compartilhar fotos das etapas · opcional|Schrittfotos teilen · optional|단계 사진 공개 · 선택
I have permission to save these photos privately|Tengo permiso para guardar estas fotos en privado|Ho il permesso di salvare queste foto in privato|Je suis autorisé à conserver ces photos en privé|この写真を非公開で保存する許可を得ています|Tenho permissão para salvar estas fotos em privado|Ich darf diese Fotos privat speichern|사진을 비공개로 저장할 동의를 받았어요
Family measure|Medida familiar|Misura di famiglia|Mesure familiale|わが家の量り方|Medida da família|Familienmaß|우리 집 계량법
Measurement basis|Base de medición|Metodo di misura|Méthode de mesure|計量の根拠|Base da medida|Messgrundlage|측정 근거
Remove ingredient|Quitar ingrediente|Rimuovi ingrediente|Retirer l’ingrédient|材料を削除|Remover ingrediente|Zutat entfernen|재료 삭제
Remove step|Quitar paso|Rimuovi passaggio|Retirer l’étape|手順を削除|Remover etapa|Schritt entfernen|단계 삭제
Delete memory|Borrar recuerdo|Elimina ricordo|Supprimer le souvenir|思い出を削除|Excluir memória|Erinnerung löschen|추억 삭제
Add the ingredient name or step.|Añade el ingrediente o el paso.|Inserisci l’ingrediente o il passaggio.|Ajoutez l’ingrédient ou l’étape.|材料名か手順を入力してください。|Inclua o ingrediente ou a etapa.|Zutat oder Schritt ergänzen.|재료명이나 단계를 입력하세요.
Check amount, unit and measurement basis.|Revisa cantidad, unidad y método de medición.|Verifica quantità, unità e metodo di misura.|Vérifiez la quantité, l’unité et la méthode de mesure.|分量・単位・計量方法を確認してください。|Confira quantidade, unidade e método de medição.|Menge, Einheit und Messgrundlage prüfen.|분량과 단위, 측정 근거를 확인하세요.
Keep each step on one line. Add another step with +.|Un paso por línea. Añade otro con +.|Un passaggio per riga. Aggiungine un altro con +.|Une étape par ligne. Ajoutez-en une avec +.|手順は1行ずつ。＋で追加できます。|Uma etapa por linha. Adicione outra com +.|Ein Schritt pro Zeile. Mit + weitere hinzufügen.|한 줄에 한 단계씩 적고 +로 추가하세요.
Use a complete recipe line or untick this highlight.|Usa una línea completa de la receta o desmarca este punto.|Usa una riga intera della ricetta o togli la spunta.|Reprenez une ligne entière de la recette ou décochez ce point.|レシピの1行をそのまま使うか、チェックを外してください。|Use uma linha completa da receita ou desmarque o destaque.|Ganze Rezeptzeile übernehmen oder Haken entfernen.|레시피 한 줄을 그대로 쓰거나 선택을 해제하세요.
Start interview|Iniciar entrevista|Inizia l’intervista|Commencer l’entretien|取材を始める|Iniciar entrevista|Interview starten|인터뷰 시작
Organize recipe|Organizar receta|Organizza ricetta|Organiser la recette|レシピをまとめる|Organizar receita|Rezept ordnen|레시피 정리
Import & publish|Importar y publicar|Importa e pubblica|Importer et publier|取り込み・公開|Importar e publicar|Importieren und veröffentlichen|가져오기 및 공개
Paste into a new AI chat. Ask your family first.|Pega en un chat nuevo de IA. Pide permiso primero.|Incolla in una nuova chat IA. Prima chiedi il permesso.|Collez dans une nouvelle discussion IA. Demandez d’abord la permission.|家族の了承を得て、新しいAIチャットに貼り付けてください。|Cole em um novo chat de IA. Peça permissão primeiro.|In einen neuen KI-Chat einfügen. Frag zuerst deine Familie.|가족에게 먼저 동의를 구하고 새 AI 대화에 붙여넣으세요.
Paste into the same chat. You can save a draft anytime.|Pega en el mismo chat. Guarda un borrador cuando quieras.|Incolla nella stessa chat. Puoi salvare una bozza quando vuoi.|Collez dans le même fil. Enregistrez un brouillon à tout moment.|同じチャットに貼り付けてください。途中でも保存できます。|Cole no mesmo chat. Salve um rascunho quando quiser.|Im selben Chat einfügen. Entwürfe kannst du jederzeit speichern.|같은 대화에 붙여넣으세요. 언제든 초안을 저장할 수 있어요.
Our story|Historia|Storia|Notre histoire|想い|História|Über uns|이야기
Our album|Mi álbum|Album|Mon album|家族のアルバム|Meu álbum|Mein Album|우리 앨범
Sign in|Entrar|Accedi|Connexion|ログイン|Entrar|Anmelden|로그인
Sign out|Salir|Esci|Sortir|ログアウト|Sair|Abmelden|로그아웃
＋ Record a dish|＋ Anotar|＋ Annota|＋ Écrire|＋ 料理を記録|＋ Anotar|＋ Festhalten|＋ 기록하기
Visit the family album|Ver el álbum familiar|Sfoglia l’album di famiglia|Ouvrir l’album de famille|家族のアルバムを見る|Ver o álbum da família|Zum Familienalbum|가족 앨범 보기
What we love about our families|Lo que admiramos de nuestra familia|L’orgoglio di famiglia|Ce qui fait notre fierté|うちの家族の自慢|O orgulho da nossa família|Was uns stolz macht|우리 가족 자랑
Family specialties|Especialidades de casa|Specialità di famiglia|Spécialités de famille|わが家の得意料理|Especialidades da família|Familienrezepte|우리 집 대표 요리
Everyone|Todos|Tutti|Tout le monde|みんな|Todos|Alle|모두
From the albums|Álbumes de familia|Album di famiglia|Albums de famille|家族のアルバム|Álbuns de família|Familienalben|가족 앨범
By|De|Di|Par|作った人|Por|Von|만든 사람
Share ↗|Compartir ↗|Condividi ↗|Partager ↗|共有 ↗|Partilhar ↗|Teilen ↗|공유 ↗
Original|Original|Originale|Original|原文|Original|Original|원문
Copied|Copiado|Copiato|Copié|コピー済み|Copiado|Kopiert|복사됨
Copy original|Copiar original|Copia originale|Copier l’original|原文をコピー|Copiar original|Original kopieren|원문 복사
Ingredients|Ingredientes|Ingredienti|Ingrédients|材料|Ingredientes|Zutaten|재료
Method|Preparación|Preparazione|Préparation|作り方|Preparo|Zubereitung|만드는 법
Unconfirmed|Sin confirmar|Da verificare|À confirmer|未確認|A confirmar|Unbestätigt|미확인
What to look for|En qué fijarse|A cosa fare attenzione|Les signes à observer|見極めのコツ|O que observar|Worauf achten|확인할 점
Cooking conditions|Condiciones de cocción|Condizioni di cottura|Conditions de cuisson|調理条件|Condições de preparo|Garbedingungen|조리 조건
Yield|Cantidad final|Quantità finale|Quantité obtenue|出来上がりの量|Rendimento|Ergibt|완성량
Substitutions|Alternativas|Sostituzioni|Substitutions|代用できるもの|Substituições|Alternativen|대체 재료
Storage|Conservación|Conservazione|Conservation|保存方法|Conservação|Aufbewahrung|보관
Open questions|Preguntas pendientes|Domande aperte|Questions en suspens|次に聞きたいこと|Perguntas em aberto|Offene Fragen|더 물어볼 것
Letters from other kitchens|Cartas de otras cocinas|Lettere da altre cucine|Courrier des autres cuisines|よその台所からの便り|Cartas de outras cozinhas|Post aus anderen Küchen|다른 주방에서 온 편지
Interview guide|Guía de entrevista|Guida alle domande|Guide d’entretien|聞き方|Guia de entrevista|Fragehilfe|인터뷰 안내
Contribute|Colaborar|Contribuisci|Participer|参加する|Contribuir|Mitmachen|참여
Privacy & terms|Privacidad y uso|Privacy e condizioni|Confidentialité et conditions|プライバシーと規約|Privacidade e termos|Datenschutz und Regeln|개인정보 및 약관
Lunar New Year|Año Nuevo lunar|Capodanno lunare|Nouvel An lunaire|春節|Ano Novo Lunar|Mondneujahr|설날
Home for Lunar New Year · Interview Mum|A casa por el Año Nuevo lunar · Entrevista a mamá|A casa per il Capodanno lunare · Intervista la mamma|En famille pour le Nouvel An lunaire · Interview de maman|春節の帰省に、お母さんをインタビュー|Em casa no Ano Novo Lunar · Entreviste a mãe|Zum Mondneujahr daheim · Interview mit Mama|설날에 집에서 엄마 인터뷰하기
Interview Mum this Lunar New Year|Entrevista a mamá este Año Nuevo lunar|Intervista la mamma per il Capodanno lunare|Interviewe maman pour le Nouvel An lunaire|春節にお母さんをインタビュー|Entreviste a mãe neste Ano Novo Lunar|Interviewe Mama zum Mondneujahr|이번 설날엔 엄마를 인터뷰해요
Mum, I’m working.|Mamá, estoy trabajando.|Mamma, sto lavorando.|Maman, je travaille !|お母さん、遊んでないよ。|Mãe, estou trabalhando.|Mama, ich arbeite.|엄마, 나 노는 거 아니야.
You’re my cover story!|¡Hoy sales en portada!|Sei tu in copertina!|C’est toi qui fais la une !|今日はお母さんが主役！|Você é a capa de hoje!|Du bist meine Titelstory!|오늘의 주인공은 엄마야!
Want a break from chores and a grin from Mum? Hold up your phone like a microphone. “Mum, if the whole world could try just one of your dishes, which one would steal the show?”|¿Quieres descansar de las tareas y hacer sonreír a mamá? Usa el móvil como micrófono. «Mamá, si el mundo pudiera probar un solo plato tuyo, ¿cuál elegirías?»|Vuoi una pausa dalle faccende e un sorriso della mamma? Usa il telefono come microfono. «Mamma, se il mondo potesse assaggiare un solo tuo piatto, quale sceglieresti?»|Envie de souffler un peu et de faire sourire maman ? Tends ton téléphone comme un micro. « Maman, si le monde entier ne pouvait goûter qu’un seul de tes plats, lequel choisirais-tu ? »|家事をちょっと休んで、お母さんを笑わせよう。スマホをマイクにして「お母さん、世界中の人に一品だけ食べてもらうなら、どれにする？」|Quer uma pausa nas tarefas e um sorriso da mãe? Use o celular como microfone. “Mãe, se o mundo pudesse provar só um prato seu, qual seria?”|Lust auf eine Pause vom Abwasch und ein Lächeln von Mama? Nimm dein Handy als Mikro. „Mama, wenn die ganze Welt nur ein Gericht von dir probieren dürfte, welches wäre es?“|집안일도 잠깐 쉬고 엄마도 웃게 해 볼까요? 휴대폰을 마이크처럼 들고 물어보세요. “엄마, 전 세계에 딱 한 가지 요리를 선보인다면 뭘 고를 거야?”
Get my interview prompts|Ver las preguntas|Prendi le domande|Voir les questions|質問メモを見る|Ver perguntas|Zum Spickzettel|인터뷰 질문 보기
Interview prompts|Preguntas|Domande|Questions|質問メモ|Perguntas|Fragen|인터뷰 질문
Pick a fun question|Elige una pregunta|Scegli una domanda|Choisis une question|質問を選ぶ|Escolha uma pergunta|Frage aussuchen|질문 뽑기
Our family cook, front-page news!|¡Nuestra chef en portada!|La nostra chef in prima pagina!|Notre cheffe fait la une !|わが家の料理人が一面に！|Nossa chef na capa!|Unsere Küchenstars auf der Titelseite!|우리 집 요리사가 1면에!
Dinner’s ready!|¡A comer!|A tavola!|À table !|ごはんだよ！|À mesa!|Essen ist fertig!|밥 먹자!
A space for the first family photo.|Un lugar para la primera foto familiar.|Qui ci sarà la prima foto di famiglia.|Une place pour la première photo de famille.|最初の家族写真はここに。|Espaço para a primeira foto de família.|Platz fürs erste Familienfoto.|첫 가족사진을 위한 자리.
No styling needed. Catch the moment someone brings the dish to the table.|No hace falta posar. Basta con ese instante en que el plato llega a la mesa.|Basta una foto di chi porta il piatto in tavola.|Pas besoin de poser. Saisissez l’instant où le plat arrive à table.|料理を食卓に運ぶ瞬間を、そのまま撮ってみよう。|Basta registrar o momento em que o prato chega à mesa.|Fotografiere einfach den Moment, in dem das Essen auf den Tisch kommt.|요리를 식탁에 올리는 순간을 담아 보세요.
Save a private page →|Guardar en privado →|Salva in privato →|Garder en privé →|非公開で保存 →|Guardar em privado →|Privat speichern →|비공개로 저장 →
""")

READING.update(
    labels("""
My signature dish|Mi especialidad|La mia specialità|Ma spécialité|私の得意料理|Minha especialidade|Meine Spezialität|내가 자신 있는 요리
Likes from other families|Me gusta de otras familias|Mi piace da altre famiglie|Mentions J’aime des familles|ほかの家族からのいいね|Curtidas de outras famílias|Gefällt anderen Familien|다른 가족의 좋아요
Times other families said they made it|Veces que otras familias me dijeron que les salió bien|Quante volte altre famiglie mi hanno detto che ci sono riuscite|Réussites racontées par d’autres familles|ほかの家族から届いた「できたよ」の数|Vezes que outras famílias me contaram que conseguiram|So oft haben mir andere Familien geschrieben, dass es geklappt hat|다른 가족이 성공했다고 알려온 횟수
Also on the table in|También ha llegado a las mesas de|In tavola anche qui|À table aussi ici|こんな場所の食卓にも|Também chegou às mesas de|Auch hier auf dem Tisch|이곳 식탁에도 올랐어요
Save picture|Guardar imagen|Salva immagine|Enregistrer l’image|画像を保存|Salvar imagem|Bild speichern|이미지 저장
Share with family|Compartir con la familia|Condividi in famiglia|Partager en famille|家族に送る|Compartilhar com a família|Mit der Familie teilen|가족과 공유
Download picture|Descargar imagen|Scarica immagine|Télécharger l’image|画像をダウンロード|Baixar imagem|Bild herunterladen|이미지 다운로드
Send picture|Enviar imagen|Invia immagine|Envoyer l’image|画像を送る|Enviar imagem|Bild senden|사진 보내기
Press and hold the picture to save it, then share it with family.|Mantén pulsada la imagen para guardarla y compártela con tu familia.|Tieni premuta la foto per salvarla e condividila con la famiglia.|Appuyez longuement sur l’image pour l’enregistrer puis la partager.|画像を長押しして保存し、家族に送ってください。|Pressione a imagem para salvá-la e enviá-la à família.|Bild gedrückt halten, speichern und mit der Familie teilen.|사진을 길게 눌러 저장하고 가족에게 보내세요.
See how to make it|Ver la receta|Guarda la ricetta|Voir la recette|作り方を見る|Ver a receita|Zum Rezept|만드는 법 보기
""")
)

READING.update(
    labels("""
Translate letter|Traducir carta|Traduci lettera|Traduire le message|手紙を翻訳|Traduzir carta|Brief übersetzen|편지 번역
Copy only this public letter. The translation stays in this tab.|Copia solo esta carta pública. La traducción queda en esta pestaña.|Copia solo questa lettera pubblica. La traduzione resta in questa scheda.|Copiez uniquement ce message public. La traduction reste dans cet onglet.|この公開された手紙の本文だけをコピーします。翻訳はこのタブにのみ表示されます。|Copie apenas esta carta pública. A tradução fica nesta aba.|Nur dieser öffentliche Brief wird kopiert. Die Übersetzung bleibt in diesem Tab.|공개 편지 본문만 복사합니다. 번역은 이 탭에만 표시됩니다.
Show translation|Ver traducción|Mostra traduzione|Voir la traduction|訳文を見る|Ver tradução|Übersetzung zeigen|번역 보기
On-device translation · check the original|Traducción del dispositivo · comprueba el original|Traduzione sul dispositivo · verifica l’originale|Traduction sur cet appareil · vérifier l’original|端末での翻訳・原文もご確認ください|Tradução no aparelho · confira o original|Auf dem Gerät übersetzt · Original prüfen|기기 번역 · 원문도 확인하세요
Translation reviewed by the family|Traducción revisada por la familia|Traduzione rivista dalla famiglia|Traduction relue par la famille|ご家族が確認した訳文|Tradução revisada pela família|Von der Familie geprüfte Übersetzung|가족이 확인한 번역
Your temporary translation · check the original|Traducción temporal · revisa el original|Traduzione temporanea · controlla l’originale|Traduction temporaire · vérifier l’original|一時的な翻訳・原文もご確認ください|Tradução temporária · confira o original|Vorläufige Übersetzung · Original prüfen|임시 번역 · 원문도 확인하세요
Download language pack and translate|Descargar idioma y traducir|Scarica la lingua e traduci|Télécharger la langue et traduire|言語をダウンロードして翻訳|Baixar idioma e traduzir|Sprachpaket laden und übersetzen|언어 팩 다운로드 및 번역
Translate with your own AI|Traducir con tu IA|Traduci con la tua IA|Traduire avec votre IA|自分のAIで翻訳|Traduzir com sua IA|Mit eigener KI übersetzen|내 AI로 번역하기
Preview the text|Ver el texto|Anteprima del testo|Aperçu du texte|内容を確認|Ver o texto|Text ansehen|내용 미리보기
Copy translation request|Copiar solicitud de traducción|Copia richiesta di traduzione|Copier la demande de traduction|翻訳の依頼文をコピー|Copiar pedido de tradução|Übersetzungsanfrage kopieren|번역 요청 복사
Paste the whole reply|Pega la respuesta completa|Incolla la risposta completa|Collez la réponse complète|回答をすべて貼り付け|Cole a resposta completa|Ganze Antwort einfügen|답변 전체 붙여넣기
Read side by side|Leer con el original|Leggi con l’originale|Lire avec l’original|原文と読み比べる|Ler com o original|Mit Original lesen|원문과 함께 보기
Copy into a new chat. Only public recipe text and the family quote are included. Your translation disappears on reload.|Pega en un chat nuevo. Solo incluye la receta pública y la frase familiar. Al recargar, la traducción se borra.|Incolla in una nuova chat. Solo ricetta pubblica e frase di famiglia. Ricaricando si perde la traduzione.|Collez dans une nouvelle discussion. Seuls la recette publique et les mots de la famille sont inclus. La traduction disparaît au rechargement.|新しいチャットに貼り付けてください。公開レシピと家族の一言だけです。再読み込みで訳文は消えます。|Cole em uma nova conversa. Apenas a receita pública e a frase da família. A tradução some ao recarregar.|In einen neuen Chat einfügen. Nur öffentliches Rezept und Familienzitat. Beim Neuladen verschwindet die Übersetzung.|새 대화에 붙여넣으세요. 공개 레시피와 가족의 한마디만 포함됩니다. 새로고침하면 번역이 사라집니다.
Ask your AI to check the lines, numbers and units, then paste the complete reply again.|Pide a tu IA que revise líneas, números y unidades y pega la respuesta completa.|Chiedi di verificare righe, numeri e unità e incolla tutta la risposta.|Faites vérifier lignes, nombres et unités puis collez la réponse entière.|行数・数字・単位をAIに確認し、回答全文を貼り直してください。|Peça para conferir linhas, números e unidades e cole a resposta completa.|Zeilen, Zahlen und Einheiten prüfen lassen und die ganze Antwort erneut einfügen.|AI에 줄 수와 숫자, 단위를 확인해 달라고 한 뒤 전체 답변을 다시 붙여넣으세요.
""")
)

READING.update(
    labels("""
See the method|Ver preparación|Preparazione|Voir la préparation|作り方を見る|Ver preparo|Zubereitung|만드는 법
Share this dish ↗|Compartir ↗|Condividi ↗|Partager ↗|シェア ↗|Compartilhar ↗|Teilen ↗|공유 ↗
Make my version|Mi versión|La mia versione|Ma version|わが家版を作る|Minha versão|Meine Variante|우리 집 버전
Leave a Star|Dar una estrella|Dai una stella|Mettre une étoile|星を贈る|Dar estrela|Stern geben|별 보내기
Remove my Star|Quitar mi estrella|Rimuovi la stella|Retirer mon étoile|星を取り消す|Remover estrela|Stern entfernen|별 취소
Adapted from|Adaptado de|Ispirato a|Recette adaptée de|教わった家族|Adaptado de|Nach einem Rezept von|배운 곳
In our family album|En nuestro álbum familiar|Nel nostro album di famiglia|Dans notre album de famille|うちのアルバム|No nosso álbum de família|In unserem Familienalbum|우리 가족 앨범
See the cook’s keepsake|Ver el recuerdo de quien cocina|Vedi il ricordo di chi cucina|Voir le souvenir en cuisine|作った人の記念写真を見る|Ver a lembrança de quem cozinha|Erinnerungsfoto ansehen|요리한 분의 기념사진 보기
Open family honors|Ver los logros familiares|Riconoscimenti di famiglia|Fiertés de famille|家族の記念カードを見る|Ver conquistas da família|Familienerfolge ansehen|가족의 자랑 보기
Open recipe card|Ver tarjeta de la receta|Apri scheda della ricetta|Voir la fiche recette|レシピカードを見る|Ver cartão da receita|Rezeptkarte öffnen|레시피 카드 보기
Cooking notes on other versions|Pruebas de otras versiones|Prove di altre versioni|Essais des autres versions|ほかの版で作った記録|Testes de outras versões|Kochberichte zu anderen Versionen|다른 버전으로 만든 기록
Open recreation|Ver cómo le salió|Guarda il risultato|Voir le résultat|作ってみた記録を見る|Ver o resultado|Ergebnis ansehen|따라 만든 기록 보기
Previous|Anterior|Precedente|Précédent|前へ|Anterior|Zurück|이전
Next|Siguiente|Avanti|Suivant|次へ|Próxima|Weiter|다음
On-device|Traducción automática|Traduzione automatica|Traduction automatique|端末翻訳|Tradução automática|Maschinell übersetzt|기기 번역
Unverified family knowledge. Check allergens and local food safety guidance. Clarify uncertain conditions before cooking.|Receta familiar sin verificar. Revisa los alérgenos y las normas locales de seguridad alimentaria. Aclara las dudas antes de cocinar.|Ricetta di famiglia non verificata. Controlla allergeni e indicazioni locali sulla sicurezza alimentare. Chiarisci i dubbi prima di cucinare.|Recette familiale non vérifiée. Vérifiez les allergènes et les recommandations locales de sécurité alimentaire. Éclaircissez les doutes avant de cuisiner.|安全性を検証していない家庭のレシピです。アレルゲンと地域の食品安全指針を確認し、不明点は調理前にご家族に聞いてください。|Receita familiar não verificada. Confira os alérgenos e as orientações locais de segurança alimentar. Tire as dúvidas antes de cozinhar.|Ungeprüftes Familienrezept. Allergene und örtliche Hinweise zur Lebensmittelsicherheit prüfen. Offene Fragen vor dem Kochen klären.|안전성이 검증되지 않은 가정 레시피입니다. 알레르기 유발 물질과 지역 식품 안전 지침을 확인하고 궁금한 점은 요리 전에 물어보세요.
""")
)

READING.update(
    labels("""
One step at a time|Paso a paso|Passo per passo|Pas à pas|一つずつ見る|Passo a passo|Schritt für Schritt|한 단계씩 보기
Show all steps|Ver todos los pasos|Tutti i passaggi|Toutes les étapes|すべて見る|Ver todas as etapas|Alle Schritte|전체 단계 보기
Next step|Siguiente paso|Passo successivo|Étape suivante|次の手順|Próxima etapa|Nächster Schritt|다음 단계
Previous step|Paso anterior|Passo precedente|Étape précédente|前の手順|Etapa anterior|Voriger Schritt|이전 단계
Write to the family|Escribir a la familia|Scrivi alla famiglia|Écrire à la famille|家族に伝える|Escrever à família|Der Familie schreiben|가족에게 글쓰기
Tried it? Write to the family|¿Lo probaste? Cuéntaselo a la familia|Hai provato? Raccontalo alla famiglia|Vous avez essayé ? Écrivez à la famille|作ってみたら、ご家族にひとこと|Experimentou? Conte à família|Ausprobiert? Schreib der Familie|만들어 보셨나요? 가족에게 알려 주세요
You can also ask about a step you found tricky.|También puedes preguntar por algún paso difícil.|Puoi anche chiedere aiuto per un passaggio difficile.|Vous pouvez aussi poser une question sur une étape difficile.|わからなかった手順も質問できます。|Você também pode perguntar sobre uma etapa difícil.|Du kannst auch nach einem schwierigen Schritt fragen.|어려웠던 단계에 대해 물어보셔도 돼요.
Sign in to write|Entrar para escribir|Accedi per scrivere|Se connecter pour écrire|ログインして書く|Entrar para escrever|Zum Schreiben anmelden|로그인하고 글쓰기
First visit? Create a family album|¿Primera visita? Crea un álbum familiar|Prima visita? Crea un album di famiglia|Première visite ? Créez un album de famille|初めての方は家族のアルバムを作成|Primeira visita? Crie um álbum de família|Neu hier? Familienalbum anlegen|처음이세요? 가족 앨범 만들기
Choose a letter type|Elige el tipo de carta|Scegli il tipo di lettera|Choisir un type de lettre|内容を選択|Escolha o tipo de carta|Art des Briefes wählen|글 종류 선택
Letter type|Tipo de carta|Tipo di lettera|Type de lettre|お便りの種類|Tipo de carta|Art des Briefes|글 종류
I made it|¡Me salió!|Ce l’ho fatta!|J’ai réussi !|できました！|Consegui!|Es ist gelungen!|성공했어요
Attempt|Así fue mi intento|Il mio tentativo|Mon essai|作ってみた記録|Minha tentativa|Mein Versuch|시도해 봤어요
Clarification|Pregunta o corrección|Domanda o correzione|Question ou correction|質問・訂正|Pergunta ou correção|Frage oder Korrektur|질문 또는 정정
Safety concern|Aviso de seguridad alimentaria|Sicurezza alimentare|Alerte de sécurité alimentaire|食品安全について|Segurança alimentar|Hinweis zur Lebensmittelsicherheit|식품 안전 주의
What changed|Qué cambié|Cosa ho cambiato|Mes adaptations|変えたところ|O que mudei|Was ich geändert habe|다르게 한 점
Result, reflections or question|Resultado, impresiones o pregunta|Risultato, impressioni o domanda|Résultat, impressions ou question|感想・結果・質問|Resultado, impressões ou pergunta|Ergebnis, Eindrücke oder Frage|결과, 소감 또는 질문
Where you tried it · optional|Lugar de preparación · opcional y público|Dove hai provato · facoltativo e pubblico|Lieu de l’essai · public et facultatif|作った場所・公開は任意|Onde preparou · opcional e público|Kochort · freiwillig und öffentlich|요리한 곳 · 선택 시 공개
Country or territory|País o territorio|Paese o territorio|Pays ou territoire|国・地域|País ou território|Land oder Gebiet|국가 또는 지역
Region · optional|Región · opcional|Regione · facoltativa|Région · facultative|都道府県・任意|Região · opcional|Region · optional|지역 · 선택
City · optional|Ciudad · opcional|Città · facoltativa|Ville · facultative|都市・任意|Cidade · opcional|Ort · optional|도시 · 선택
Photo · optional, compressed copies only|Foto opcional, solo copias comprimidas|Foto facoltativa, solo copie compresse|Photo facultative, copies compressées uniquement|写真は任意、圧縮版のみ保存|Foto opcional, apenas cópias comprimidas|Foto optional, nur komprimierte Kopien|사진 선택 사항, 압축본만 저장
I have permission from the photographer and everyone pictured for this use|Tengo permiso de quien hizo la foto y de todas las personas que aparecen.|Ho il consenso di chi ha scattato la foto e di tutte le persone ritratte.|J’ai l’accord du photographe et de toutes les personnes sur la photo.|撮影者と写っている全員の同意を得ています。|Tenho permissão de quem tirou a foto e de todos que aparecem nela.|Alle abgebildeten Personen und die Person hinter der Kamera stimmen zu.|촬영자와 사진에 나온 모든 사람의 동의를 받았습니다.
Publish this letter and any supplied location under our family name. No addresses|Acepto publicar esta carta y el lugar indicado con el nombre de mi familia. Sin direcciones.|Autorizzo la pubblicazione della lettera e del luogo indicato a nome della famiglia. Niente indirizzi.|Je publie cette lettre et le lieu indiqué au nom de ma famille. Sans adresse précise.|家族名でこの手紙と入力した地域を公開します。住所は書きません。|Autorizo publicar esta carta e o local informado em nome da família. Sem endereço.|Brief und Ortsangabe unter unserem Familiennamen veröffentlichen. Keine Adressen.|우리 가족 이름으로 이 글과 입력한 지역을 공개합니다. 상세 주소는 적지 않습니다.
Send public letter|Publicar carta|Pubblica la lettera|Publier la lettre|公開する|Publicar carta|Brief veröffentlichen|공개 글 보내기
Share recreation ↗|Compartir mi experiencia ↗|Condividi la prova ↗|Partager mon essai ↗|作った記録をシェア ↗|Compartilhar experiência ↗|Versuch teilen ↗|요리 기록 공유 ↗
Thank you for trying our family’s recipe.|Gracias por probar nuestra receta familiar.|Grazie per aver provato la ricetta di famiglia.|Merci d’avoir essayé notre recette de famille.|うちのレシピを試してくれてありがとう。|Agradecemos por experimentar a receita da nossa família.|Danke, dass ihr unser Familienrezept ausprobiert habt.|우리 가족 레시피로 만들어 주셔서 고마워요.
Send public thanks from our family|Agradecer públicamente en familia|Ringrazia pubblicamente a nome della famiglia|Remercier publiquement au nom de la famille|家族の名前でお礼を公開|Agradecer publicamente em nome da família|Öffentlich im Namen der Familie danken|가족 이름으로 감사 인사 공개
Withdraw thanks|Retirar agradecimiento|Ritira il ringraziamento|Retirer les remerciements|お礼を取り下げる|Retirar agradecimento|Dank zurücknehmen|감사 인사 취소
Read and thank them|Leer y agradecer|Leggi e ringrazia|Lire et remercier|読んでお礼を伝える|Ler e agradecer|Lesen und danken|읽고 감사 전하기
The family sent their thanks|La familia te dio las gracias|La famiglia ha ringraziato|La famille vous remercie|ご家族からお礼が届きました|A família agradeceu|Die Familie bedankt sich|가족이 감사를 전했어요
Letter deleted.|Carta eliminada.|Lettera eliminata.|Lettre supprimée.|便りを削除しました。|Carta excluída.|Brief gelöscht.|편지를 삭제했습니다.
With photo|Con foto|Con foto|Avec photo|写真付き|Com foto|Mit Foto|사진 첨부
Delete letter|Eliminar carta|Elimina lettera|Supprimer la lettre|便りを削除|Excluir carta|Brief löschen|편지 삭제
This permanently deletes the letter and any attached photo.|La carta y la foto adjunta se eliminarán de forma permanente.|La lettera e l’eventuale foto allegata saranno eliminate definitivamente.|La lettre et son éventuelle photo seront supprimées définitivement.|便りと添付写真は削除され、元に戻せません。|A carta e a foto anexada serão excluídas permanentemente.|Der Brief und ein angehängtes Foto werden endgültig gelöscht.|편지와 첨부 사진은 삭제되며 복구할 수 없습니다.
My favorites|Mis favoritos|I miei preferiti|Mes favoris|お気に入り|Meus favoritos|Meine Favoriten|내 즐겨찾기
My agreements|Clasificaciones que apoyé|Classificazioni che ho approvato|Classements que j’ai approuvés|賛成した判定|Classificações que apoiei|Meine Zustimmungen|내가 동의한 판정
Currently unavailable|No disponible por ahora|Al momento non disponibile|Indisponible pour le moment|現在表示できません|Indisponível no momento|Derzeit nicht verfügbar|지금은 볼 수 없어요
Star a dish to save it here.|Dale una estrella a un plato para guardarlo aquí.|Dai una stella a un piatto per salvarlo qui.|Donnez une étoile à un plat pour le retrouver ici.|星をつけた料理がここに並びます。|Dê uma estrela a um prato para guardá-lo aqui.|Gib einem Gericht einen Stern, um es hier zu speichern.|요리에 별을 누르면 여기에 저장돼요.
My cooking letters|Mis cartas de cocina|Le mie lettere dalla cucina|Mes lettres de cuisine|作って送ったお便り|Minhas cartas da cozinha|Meine Küchenbriefe|내가 보낸 요리 기록
Start a family album|Crear un álbum familiar|Crea un album di famiglia|Créer un album de famille|家族のアルバムを作る|Criar um álbum de família|Familienalbum anlegen|가족 앨범 만들기
Welcome home|Bienvenido a casa|Bentornati a casa|Bienvenue à la maison|おかえりなさい|Boas-vindas|Willkommen zu Hause|어서 오세요
Create album|Crear álbum|Crea album|Créer l’album|アルバムを作る|Criar álbum|Album anlegen|앨범 만들기
Private login name|Usuario privado|Nome utente privato|Identifiant privé|ログイン名・非公開|Nome de usuário privado|Privater Anmeldename|로그인 이름 · 비공개
Family album name (public credit)|Nombre público del álbum familiar|Nome pubblico dell’album di famiglia|Nom public de l’album familial|家族のアルバム名・公開|Nome público do álbum de família|Öffentlicher Name des Familienalbums|가족 앨범 이름 · 공개
My family authorized me to manage this album|Mi familia me autorizó a gestionar el álbum.|La mia famiglia mi autorizza a gestire l’album.|Ma famille m’autorise à gérer cet album.|家族の許可を得て管理します。|Minha família me autorizou a gerenciar este álbum.|Meine Familie erlaubt mir, dieses Album zu verwalten.|가족에게 앨범 관리 동의를 받았습니다.
""")
)

READING.update(
    labels("""
Explore|Explorar|Esplora|Explorer|見つける|Explorar|Entdecken|탐색
Search|Buscar|Cerca|Rechercher|検索|Buscar|Suchen|검색
Surprise me|Al azar|A sorpresa|Au hasard|おまかせ|Surpreenda-me|Zufallsrezept|무작위 추천
Filters|Filtros|Filtri|Filtres|絞り込み|Filtros|Filter|필터
Clear|Borrar|Azzera|Effacer|クリア|Limpar|Zurücksetzen|초기화
Dish, ingredient, family…|Plato, ingrediente, familia…|Piatto, ingrediente, famiglia…|Plat, ingrédient, famille…|料理名、食材、家族…|Prato, ingrediente, família…|Gericht, Zutat, Familie…|요리, 재료, 가족…
Dish|Plato|Piatto|Plat|料理名|Prato|Gericht|요리
Festival|Fiesta|Festività|Fête|祝祭日|Festa|Fest|명절
Relationship|Parentesco|Parentela|Lien familial|続柄|Parentesco|Verwandtschaft|가족 관계
Region|Región|Regione|Région|地域|Região|Region|지역
Family|Familia|Famiglia|Famille|家族|Família|Familie|가족
Cook|Cocinero/a|Cuoco/a|Chef|作った人|Cozinheiro/a|Koch/Köchin|요리한 분
Showing close matches|Resultados similares|Risultati simili|Résultats proches|近い結果を表示|Resultados semelhantes|Ähnliche Treffer|비슷한 결과
No matches. Try another word?|¿Probamos otra palabra?|Proviamo un’altra parola?|Essayer un autre mot ?|別の言葉で探しますか？|Tentar outra palavra?|Ein anderes Wort versuchen?|다른 단어로 찾아볼까요?
""")
)

READING.update(
    labels("""
Read|Ver|Vedi|Voir|確認|Ver|Ansehen|보기
Mom|Mamá|Mamma|Maman|お母さん|Mãe|Mama|엄마
Dad|Papá|Papà|Papa|お父さん|Pai|Papa|아빠
Grandma|Abuela|Nonna|Mamie|おばあちゃん|Avó|Oma|할머니
Grandpa|Abuelo|Nonno|Papi|おじいちゃん|Avô|Opa|할아버지
No translation yet · showing original text|Aún sin traducción · texto original|Traduzione non disponibile · testo originale|Traduction indisponible · texte original|未翻訳のため原文を表示中|Sem tradução · texto original|Noch keine Übersetzung · Originaltext|번역이 없어 원문을 표시합니다
Couldn’t switch languages. Try again.|No se pudo cambiar el idioma. Vuelve a intentarlo.|Cambio di lingua non riuscito. Riprova.|Changement de langue impossible. Réessayez.|言語を変更できませんでした。もう一度お試しください。|Não foi possível mudar o idioma. Tente novamente.|Sprachwechsel fehlgeschlagen. Versuch es erneut.|언어를 바꾸지 못했어요. 다시 시도해 주세요.
Machine translated|Traducción automática|Traduzione automatica|Traduction automatique|機械翻訳|Tradução automática|Maschinell übersetzt|기계 번역
Copy translation request|Copiar instrucción|Copia istruzioni|Copier la consigne|翻訳指示をコピー|Copiar instruções|Übersetzungsauftrag kopieren|번역 요청 복사
Side by side|En paralelo|A confronto|Côte à côte|対訳|Lado a lado|Parallel lesen|나란히 보기
""")
)

READING.update(
    labels("""
Who is the cook to you?|¿Quién cocina para ti?|Chi cucina per te?|Qui cuisine pour toi ?|作ってくれた人は？|Quem cozinha para você?|Wer kocht für dich?|누가 만들어 주셨나요?
Choose or skip|Elegir u omitir|Scegli o salta|Choisir ou passer|選択・省略可|Escolha ou pule|Auswählen oder überspringen|선택 사항
Custom name|Otro nombre|Altro nome|Autre nom|自由入力|Outro nome|Eigene Bezeichnung|직접 입력
Show it off|¡A presumir!|Fallo vedere!|Partager ma fierté|自慢する|Mostrar ao mundo|Stolz teilen|자랑하기
See our family’s fan club|Ver el club de mi familia|Il fan club di famiglia|Voir le fan-club familial|家族のファンクラブを見る|Ver o fã-clube da família|Zum Familienfanclub|우리 가족 팬클럽 보기
View recipe|Ver receta|Vedi ricetta|Voir la recette|レシピを見る|Ver receita|Rezept ansehen|레시피 보기
""")
)

READING.update(
    labels("""
Like from|Me gusta desde|Mi piace da|J’aime depuis|いいねの地域|Curtida de|Gefällt mir aus|응원 지역
Withdraw from public totals|Retirar de los totales públicos|Ritira dai totali pubblici|Retirer des statistiques publiques|公開集計から外す|Retirar dos totais públicos|Aus öffentlicher Statistik entfernen|공개 집계에서 제외
Include this place in public fan club and poster totals|Incluir este lugar en las estadísticas públicas del club y del cartel|Includi il luogo nei dati pubblici del fan club e del poster|Inclure ce lieu dans les statistiques publiques du fan-club et de l’affiche|ファンクラブとポスターの公開集計にこの地域を含める|Incluir este local nas estatísticas públicas do fã-clube e do cartaz|Diesen Ort in öffentliche Fanclub- und Posterstatistiken aufnehmen|팬클럽 및 포스터 공개 통계에 이 지역 포함
For a successful recreation, include the country or region in public fan club and poster totals|Si sale bien, incluir el país o región en los totales públicos del club y del cartel|Se riesce, includi il Paese o la regione nelle statistiche pubbliche del fan club e del poster|En cas de réussite, inclure le pays ou la région dans les statistiques publiques du fan-club et de l’affiche|再現できた場合、国・地域をファンクラブとポスターの公開集計に含める|Se conseguir, incluir país ou região nas estatísticas públicas do fã-clube e do cartaz|Bei Erfolg Land oder Region in öffentliche Fanclub- und Posterstatistiken aufnehmen|성공 시 팬클럽 및 포스터 공개 통계에 국가 또는 지역 포함
Families from|Familias de|Famiglie di|Familles de|家族のルーツ|Famílias de|Familien aus|가족의 뿌리
Family roots|Raíces familiares|Radici familiari|Racines familiales|家族のルーツ|Raízes da família|Familienwurzeln|가족의 뿌리
Recipes from families in these places|Recetas de familias de estos lugares|Ricette delle famiglie di queste zone|Recettes de familles de ces régions|この地域の家庭から届いたレシピ|Receitas de famílias dessas regiões|Rezepte von Familien aus diesen Regionen|이 지역 가족들의 레시피
About family roots|Sobre las raíces familiares|Le radici familiari|Les racines familiales|ルーツについて|Sobre as raízes familiares|Über Familienwurzeln|가족의 뿌리란
Recipe highlights|Lo especial|Punti forti|Les petits plus|こだわり|Destaques|Besonderheiten|요리 포인트
The trick!|¡El truco!|Il trucco!|Le truc !|ここがコツ！|O truque!|Der Trick!|비법!
Poster language|Idioma del cartel|Lingua del poster|Langue de l’affiche|ポスターの言語|Idioma do cartaz|Postersprache|포스터 언어
Send to family|Enviar a mi familia|Invia alla famiglia|Envoyer à mes proches|家族に送る|Enviar à família|An Familie senden|가족에게 보내기
Copy link|Copiar enlace|Copia link|Copier le lien|リンクをコピー|Copiar link|Link kopieren|링크 복사
Names|Tratamiento|Appellativi|Appellations|呼び方|Tratamento|Anrede|호칭
Save HD poster|Guardar póster HD|Salva poster HD|Enregistrer l’affiche HD|高画質で保存|Salvar pôster HD|HD-Poster speichern|고화질 포스터 저장
Save HD image ↓|Guardar imagen HD ↓|Salva immagine HD ↓|Enregistrer l’image HD ↓|高画質で保存 ↓|Salvar imagem HD ↓|HD-Bild speichern ↓|고화질 이미지 저장 ↓
""")
)

READING.update(
    labels("""
Import your cooking notes|Importar tu experiencia|Importa i tuoi appunti|Importer vos notes de cuisine|作ってみた記録を取り込む|Importar suas anotações|Kochnotizen importieren|요리 기록 가져오기
Organize with your AI|Organiza con tu IA|Organizza con la tua IA|Avec votre IA|自分のAIで整理|Organize com sua IA|Mit deiner KI ordnen|내 AI로 정리
Copy prompt and recipe|Copiar instrucciones y receta|Copia istruzioni e ricetta|Copier la consigne et la recette|指示とレシピをコピー|Copiar instruções e receita|Anleitung und Rezept kopieren|지시문과 레시피 복사
View prompt|Ver instrucciones|Vedi istruzioni|Voir la consigne|指示を見る|Ver instruções|Anleitung ansehen|지시문 보기
Preview|Vista previa|Anteprima|Aperçu|プレビュー|Prévia|Vorschau|미리보기
Or upload a file|O sube un archivo|Oppure carica un file|Ou importer un fichier|またはファイルを選択|Ou envie um arquivo|Oder Datei hochladen|또는 파일 업로드
Review before publishing|Revisa antes de publicar|Controlla prima di pubblicare|Vérifier avant publication|公開前に確認|Revise antes de publicar|Vor Veröffentlichung prüfen|게시 전 확인
Edit or add details|Editar o añadir detalles|Modifica o integra|Modifier ou compléter|編集・追記|Editar ou complementar|Bearbeiten oder ergänzen|수정 또는 추가
Kitchen notes · optional|Notas · opcional|Note · facoltative|Notes · facultatif|調理メモ・任意|Notas · opcional|Küchennotizen · optional|조리 메모 · 선택
Where I found ingredients|Dónde compré los ingredientes|Dove ho trovato gli ingredienti|Où j’ai trouvé les ingrédients|材料の入手先|Onde encontrei os ingredientes|Woher ich die Zutaten habe|재료 구입처
Substitutions|Sustituciones|Sostituzioni|Substitutions|代用した材料|Substituições|Ersatzzutaten|대체 재료
How it turned out|Resultado|Risultato|Résultat|仕上がり|Resultado|Ergebnis|실제 결과
What went wrong|Dificultades|Difficoltà|Difficultés|困ったこと|Dificuldades|Schwierigkeiten|어려웠던 점
Compare with original|Comparar con el original|Confronta con l’originale|Comparer à l’original|元のレシピと比較|Comparar com o original|Mit dem Original vergleichen|원본과 비교
Original yield|Cantidad original|Resa originale|Quantité initiale|元の分量|Rendimento original|Originalmenge|원래 분량
Actual yield|Cantidad final|Resa effettiva|Quantité obtenue|実際の分量|Rendimento real|Tatsächliche Menge|실제 분량
Both yields use the same portion size|Las raciones tienen el mismo tamaño|Le porzioni hanno le stesse dimensioni|Les portions ont la même taille|一人分の量は同じです|As porções são do mesmo tamanho|Beide haben gleich große Portionen|1인분 기준이 같아요
Change|Cambio|Modifica|Modification|変更|Alteração|Änderung|변경
Amount|Cantidad|Quantità|Quantité|分量|Quantidade|Menge|분량
Replacement|Sustitución|Sostituzione|Remplacement|代用|Substituição|Ersetzt|대체
Removed|Quitado|Rimosso|Retiré|使わなかった材料|Removido|Weggelassen|제외
Added|Añadido|Aggiunto|Ajouté|追加|Adicionado|Hinzugefügt|추가
Actual|Usado|Usato|Utilisé|実際|Usado|Verwendet|실제
Actual ingredient|Ingrediente usado|Ingrediente usato|Ingrédient utilisé|使った材料|Ingrediente usado|Verwendete Zutat|사용 재료
Actual amount|Cantidad usada|Quantità usata|Quantité utilisée|使った量|Quantidade usada|Verwendete Menge|사용량
Unit|Unidad|Unità|Unité|単位|Unidade|Einheit|단위
Reason|Motivo|Motivo|Raison|変更理由|Motivo|Grund|변경 이유
I confirm I replaced or removed this ingredient|Confirmo que sustituí u omití este ingrediente|Confermo di aver sostituito o omesso questo ingrediente|Je confirme avoir remplacé ou retiré cet ingrédient|実際に代用または省略しました|Confirmo que substituí ou retirei este ingrediente|Ich habe diese Zutat ersetzt oder weggelassen|실제로 대체하거나 제외했어요
Clear row|Borrar fila|Cancella riga|Vider la ligne|行をクリア|Limpar linha|Zeile leeren|행 지우기
Another change|Otro cambio|Altra modifica|Autre modification|変更を追加|Outra alteração|Weitere Änderung|변경 추가
More per portion|Más por ración|In più per porzione|En plus par portion|一人分の増加|A mais por porção|Mehr pro Portion|1인분당 증가
Less per portion|Menos por ración|In meno per porzione|En moins par portion|一人分の減少|A menos por porção|Weniger pro Portion|1인분당 감소
Same proportion|Misma proporción|Stessa proporzione|Même proportion|同じ割合|Mesma proporção|Gleiches Verhältnis|같은 비율
""")
)

READING.update(
    labels("""
Brag about your family!|¡Presume de tu familia!|Vantati della tua famiglia!|Vante les talents de ta famille !|家族の自慢、思いっきりどうぞ！|Mostre seu orgulho pela família!|Gib mit deiner Familie an!|우리 가족 자랑, 마음껏 해 봐요!
Don’t hold back. This is your family’s fan club.|Sin modestia. Este es el club de fans de tu familia.|Niente modestia, qui siamo nel fan club della tua famiglia.|Pas de modestie, c’est le fan-club de ta famille.|遠慮はいりません。ここはあなたの家族のファンクラブです。|Sem timidez. Este é o fã-clube da sua família.|Nur zu, das ist der Fanclub deiner Familie.|여긴 우리 가족 팬클럽이에요. 사양하지 마세요.
My mom packs more meat into a dumpling than anyone in the world!|¡Nadie en el mundo pone tanta carne en un dumpling como mi mamá!|Nessuno al mondo mette più carne nei ravioli di mia mamma!|Personne au monde ne met autant de viande dans ses raviolis que ma mère !|うちのお母さんの餃子は、お肉のぎっしり度が世界一！|Ninguém no mundo põe tanta carne nos bolinhos quanto a minha mãe!|Niemand auf der Welt packt so viel Fleisch in Teigtaschen wie meine Mama!|우리 엄마 만두는 고기가 꽉 찬 정도로 세계 1등이에요!
Please set modesty aside!!!|¡¡¡Hoy nada de modestia!!!|Oggi niente modestia!!!|Un peu moins de modestie !!!|謙遜はちょっとお休み！！！|Hoje, nada de modéstia!!!|Bescheidenheit hat heute frei!!!|겸손은 잠시 내려놔요!!!
!|!|!|!|！|!|!|!
Hide exclamation hint|Ocultar exclamación|Nascondi punto esclamativo|Masquer le point d’exclamation|感嘆符を隠す|Ocultar exclamação|Ausrufezeichen ausblenden|느낌표 숨기기
Add exclamation mark|Añadir signos de exclamación|Aggiungi punto esclamativo|Ajouter un point d’exclamation|感嘆符を付ける|Adicionar exclamação|Ausrufezeichen einfügen|느낌표 넣기
""")
)

READING.update(
    labels("""
Your like traveled about {} km!|¡Tu «me gusta» recorrió unos {} km!|Il tuo «mi piace» ha percorso circa {} km!|Ton « j’aime » a parcouru environ {} km !|あなたの「いいね」は約{}kmの旅をしたよ！|Sua curtida viajou cerca de {} km!|Dein Like ist rund {} km gereist!|좋아요가 약 {}km를 건너왔어요!
The cook might just go for seconds!|¡Igual hoy quien cocina repite de la alegría!|Che gioia, magari chi cucina farà il bis!|De quoi donner au chef envie de se resservir !|うれしくて、ご飯をもう一杯食べちゃうかも！|Quem cozinhou pode até repetir de alegria!|Vor Freude gibt’s vielleicht einen Nachschlag!|기뻐서 밥 한 공기 더 드실지도 몰라요!
Family country or region · public|País o región de la familia · público|Paese o territorio della famiglia · pubblico|Pays ou territoire de la famille · public|家族の国・地域（公開）|País ou região da família · público|Land oder Gebiet der Familie · öffentlich|가족이 사는 국가 또는 지역 · 공개
Province or state · optional, public|Provincia o estado · opcional, público|Provincia o stato · facoltativo, pubblico|Province ou État · facultatif, public|都道府県・州（任意・公開）|Estado ou província · opcional, público|Bundesland oder Provinz · optional, öffentlich|시도 또는 주 · 선택, 공개
Add family location|Añadir ubicación familiar|Aggiungi luogo di famiglia|Ajouter le lieu de résidence|家族の地域を追加|Adicionar região da família|Familienort ergänzen|가족 지역 추가
Like with location|Me gusta con mi región|Mi piace con la mia zona|Aimer avec ma région|地域を添えていいね|Curtir com minha região|Mit Region liken|지역과 함께 좋아요
Could not confirm. Refresh and try again.|No se pudo confirmar. Actualiza e inténtalo de nuevo.|Conferma non riuscita. Ricarica e riprova.|Confirmation impossible. Actualisez et réessayez.|確認できませんでした。再読み込みしてお試しください。|Sem confirmação. Atualize e tente de novo.|Bestätigung fehlgeschlagen. Neu laden und erneut versuchen.|확인하지 못했어요. 새로고침 후 다시 시도해 주세요.
""")
)

READING.update(
    labels("""
Cook with AI|Cocina con IA|Cucina con IA|Cuisiner avec l’IA|AIと作る|Cozinhe com IA|Mit KI kochen|AI와 요리하기
Copy and paste into your AI chat|Copia y pega en tu chat de IA|Copia e incolla nella chat IA|Copiez et collez dans votre chat IA|コピーしてAIチャットに貼り付ける|Copie e cole no chat de IA|Kopieren und in den KI-Chat einfügen|복사해서 AI 채팅에 붙여 넣으세요
""")
)

READING.update(
    labels("""
Family memories|Recuerdos familiares|Ricordi di famiglia|Souvenirs de famille|家族の思い出|Memórias de família|Familienerinnerungen|가족의 추억
A family story|Una historia familiar|Una storia di famiglia|Une histoire de famille|わが家の物語|Uma história de família|Eine Familiengeschichte|우리 가족 이야기
The first time I tasted it|La primera vez que lo probé|Il primo assaggio|La première fois que j’y ai goûté|初めて食べたとき|A primeira vez que provei|Als ich es zum ersten Mal probierte|처음 먹어 본 날
Why it stayed with me|Por qué lo recuerdo|Perché me lo ricordo|Pourquoi je m’en souviens|忘れられない理由|Por que ficou na memória|Warum es mir in Erinnerung blieb|기억에 남는 이유
After our conversation|Después de hablar|Dopo la chiacchierata|Après notre conversation|話を聞いて感じたこと|Depois da nossa conversa|Nach unserem Gespräch|이야기를 나누고 나서
Report or request withdrawal|Denunciar o solicitar la retirada|Segnala o chiedi la rimozione|Signaler ou demander le retrait|通報・削除依頼|Denunciar ou pedir remoção|Melden oder Entfernung beantragen|신고 또는 삭제 요청
Submit privately|Enviar en privado|Invia in privato|Envoyer en privé|非公開で送信|Enviar em privado|Vertraulich senden|비공개로 제출
Tell maintainers what needs attention. Omit private details.|Indica el problema sin dar datos privados.|Descrivi il problema senza dati privati.|Décrivez le problème sans données privées.|個人情報を含めずに問題をお知らせください。|Descreva o problema sem dados pessoais.|Beschreibe das Problem ohne private Angaben.|개인정보를 빼고 문제를 알려 주세요.
Share this page ↗|Compartir esta página ↗|Condividi questa pagina ↗|Partager cette page ↗|このページを共有 ↗|Compartilhar esta página ↗|Diese Seite teilen ↗|이 페이지 공유 ↗
Terms & privacy|Condiciones y privacidad|Termini e privacy|Conditions et confidentialité|規約とプライバシー|Termos e privacidade|Bedingungen und Datenschutz|약관 및 개인정보
Add or review translations|Gestionar traducciones|Gestisci traduzioni|Gérer les traductions|翻訳の管理|Gerenciar traduções|Übersetzungen verwalten|번역 관리
Translate into|Traducir a|Traduci in|Traduire en|翻訳先|Traduzir para|Übersetzen in|번역할 언어
Save translations|Guardar traducciones|Salva traduzioni|Enregistrer les traductions|翻訳を保存|Salvar traduções|Übersetzungen speichern|번역 저장
Remove translation|Quitar traducción|Rimuovi traduzione|Retirer la traduction|翻訳を取り下げる|Retirar tradução|Übersetzung entfernen|번역 삭제
Other languages|Otros idiomas|Altre lingue|Autres langues|その他の言語|Outros idiomas|Weitere Sprachen|다른 언어
""")
)

READING.update(
    labels("""
Make this page travel|Que llegue a más familias|Per le famiglie lontane|Pour les familles au loin|遠くの家族にも届けよう|Para as famílias distantes|Für Familien in der Ferne|멀리 있는 가족도 읽을 수 있게
Saved|Guardado|Salvato|Enregistré|保存済み|Salvo|Gespeichert|저장됨
Ask your family first. Choose languages and copy the prompt into your AI.|Pide permiso a tu familia. Elige idiomas y pega la instrucción en tu IA.|Chiedi prima alla famiglia. Scegli le lingue e incolla le istruzioni nella tua IA.|Demandez l’accord de votre famille. Choisissez les langues et copiez la consigne dans votre IA.|家族に確認し、言語を選んでお使いのAIに指示を貼り付けてください。|Peça permissão à família. Escolha os idiomas e cole as instruções na sua IA.|Frag zuerst deine Familie. Wähle die Sprachen und kopiere die Anweisung in deine KI.|먼저 가족의 동의를 받고 언어를 선택한 뒤 AI에 지시문을 붙여 넣으세요.
Required|Obligatorio|Obbligatorio|Obligatoire|必須|Obrigatório|Erforderlich|필수
e.g. Thai, Arabic|p. ej., tailandés, árabe|es. thailandese, arabo|p. ex. thaï, arabe|例：タイ語、アラビア語|ex. tailandês, árabe|z. B. Thai, Arabisch|예: 태국어, 아랍어
Paste the full reply|Pega toda la respuesta|Incolla la risposta completa|Collez la réponse complète|回答をすべて貼り付ける|Cole a resposta inteira|Ganze Antwort einfügen|답변 전체 붙여넣기
Could not read the translation. Try again or paste it.|No se pudo leer la traducción. Vuelve a intentarlo o pégala.|Impossibile leggere la traduzione. Riprova o incollala.|Impossible de lire la traduction. Réessayez ou collez-la.|翻訳を読み込めませんでした。再試行するか、貼り付けてください。|Não foi possível ler a tradução. Tente novamente ou cole o texto.|Die Übersetzung konnte nicht gelesen werden. Versuch es erneut oder füge den Text ein.|번역을 읽을 수 없어요. 다시 시도하거나 직접 붙여넣어 주세요.
Reading file…|Leyendo archivo…|Lettura del file…|Lecture du fichier…|ファイルを読み込み中…|Lendo arquivo…|Datei wird gelesen…|파일 읽는 중…
Or upload a translation (up to 500 KB)|O sube una traducción (hasta 500 KB)|O carica una traduzione (max 500 KB)|Ou importez une traduction (500 Ko max.)|または翻訳ファイルを選択（500 KBまで）|Ou envie uma tradução (até 500 KB)|Oder Übersetzung hochladen (bis 500 KB)|또는 번역 파일 업로드 (최대 500 KB)
Choose a text file up to 500 KB.|Elige un archivo de texto de hasta 500 KB.|Scegli un file di testo fino a 500 KB.|Choisissez un fichier texte de 500 Ko maximum.|500 KB以内のテキストファイルを選択してください。|Escolha um arquivo de texto de até 500 KB.|Wähle eine Textdatei bis 500 KB.|500 KB 이하의 텍스트 파일을 선택하세요.
Check wording, numbers and units. Only the languages in this reply will be updated.|Revisa el texto, los números y las unidades. Solo se actualizarán los idiomas de esta respuesta.|Controlla testo, numeri e unità. Si aggiornano solo le lingue nella risposta.|Vérifiez le texte, les nombres et les unités. Seules les langues de cette réponse seront mises à jour.|表現、数字、単位を確認してください。今回の回答に含まれる言語だけ更新されます。|Confira o texto, os números e as unidades. Só os idiomas desta resposta serão atualizados.|Prüfe Wortlaut, Zahlen und Einheiten. Nur die Sprachen in dieser Antwort werden aktualisiert.|표현과 숫자, 단위를 확인하세요. 이번 답변에 포함된 언어만 갱신됩니다.
Reviewed and authorized to display with this version.|He revisado la traducción y mi familia acepta publicarla con esta versión.|Ho verificato la traduzione e la famiglia ne autorizza la pubblicazione con questa versione.|J’ai vérifié la traduction et ma famille accepte sa publication avec cette version.|翻訳を確認し、この版での公開について家族の同意を得ました。|Revisei a tradução e minha família autorizou a publicação com esta versão.|Ich habe die Übersetzung geprüft. Meine Familie stimmt der Veröffentlichung mit dieser Version zu.|번역을 확인했고 가족이 이 버전과 함께 공개하는 데 동의했습니다.
AI estimate|Estimación de IA|Stima IA|Estimation IA|AI推定|Estimativa de IA|KI-Schätzung|AI 추정
Measurement photo|Foto de la medida|Foto della misura|Photo de la mesure|分量の写真|Foto da medida|Mengenfoto|계량 사진
Tools and conditions|Utensilios y condiciones|Utensili e condizioni|Ustensiles et conditions|道具と条件|Utensílios e condições|Hilfsmittel und Bedingungen|도구 및 조건
Festival or topic|Fiesta o tema|Festa o tema|Fête ou thème|行事・テーマ|Festa ou tema|Fest oder Thema|명절 또는 주제
Translate|Traducir|Traduci|Traduire|翻訳|Traduzir|Übersetzen|번역
Copied · paste into a new chat|Copiado · pega en un chat nuevo|Copiato · incolla in una nuova chat|Copié · collez dans un nouveau chat|コピー済み · 新しいチャットに貼り付け|Copiado · cole em um novo chat|Kopiert · in neuen Chat einfügen|복사됨 · 새 채팅에 붙여넣기
Selected · copy now|Seleccionado · copia ahora|Selezionato · copia ora|Sélectionné · copiez maintenant|選択済み · コピーしてください|Selecionado · copie agora|Ausgewählt · jetzt kopieren|선택됨 · 복사하세요
""")
)

READING.update(
    labels("""
Recipe alignment|Bando de la receta|Schieramento della ricetta|Camp de la recette|レシピの属性|Lado da receita|Rezeptgesinnung|레시피 성향
Public recipe alignments|Bandos de las recetas públicas|Schieramenti delle ricette pubbliche|Camps des recettes publiques|公開レシピの属性|Lados das receitas públicas|Gesinnung öffentlicher Rezepte|공개 레시피 성향
Good|Bien|Bene|Bien|善|Bem|Gut|선
Evil|Mal|Male|Mal|悪|Mal|Böse|악
Neutral|Neutral|Neutrale|Neutre|中立|Neutro|Neutral|중립
I want the whole world to taste this.|Quiero que todo el mundo lo pruebe.|Voglio che tutto il mondo lo assaggi.|Je veux que le monde entier y goûte.|世界中の人に食べてほしい。|Quero que o mundo todo prove isto.|Das soll die ganze Welt probieren.|온 세상 사람이 다 먹어 봤으면 좋겠다.
I want the whole world to know what I had to eat.|Quiero que todo el mundo sepa lo que me tocó comer.|Voglio che tutto il mondo sappia cosa mi è toccato mangiare.|Je veux que le monde entier sache ce que j’ai dû manger.|何を食べさせられたか世界中に知ってほしい。|Quero que o mundo todo saiba o que tive de comer.|Die ganze Welt soll wissen, was ich essen musste.|내가 뭘 먹었는지 온 세상이 알았으면 좋겠다.
I have no idea what they’re doing, but they look very confident.|No sé qué hace, pero se le ve con mucha confianza.|Non so cosa stia facendo, ma sembra avere tutto sotto controllo.|Je ne comprends rien à ce qui se passe, mais quelle assurance !|何をしているか不明だけど自信満々だ。|Não sei o que está fazendo, mas parece ter muita confiança.|Keine Ahnung, was da passiert, aber so viel Selbstvertrauen!|뭘 하는지는 모르겠지만 자신감은 넘쳐 보인다.
A family recipe worth passing down.|Una receta familiar para transmitir.|Una ricetta di famiglia da tramandare.|Une recette de famille à transmettre.|受け継ぎたい家族のレシピです。|Uma receita de família para passar adiante.|Ein Familienrezept zum Weitergeben.|물려줄 만한 가족 레시피입니다.
A family recipe worth keeping on record.|Una receta familiar para dejar constancia.|Una ricetta di famiglia da mettere agli atti.|Une recette de famille à verser au dossier.|証拠として残したい家族のレシピです。|Uma receita de família para guardar como prova.|Ein Familienrezept für die Beweisakte.|증거로 남길 만한 가족 레시피입니다.
A family recipe worth studying.|Una receta familiar digna de estudio.|Una ricetta di famiglia da studiare.|Une recette de famille qui mérite une étude.|研究に値する家族のレシピです。|Uma receita de família digna de estudo.|Ein erforschenswertes Familienrezept.|연구할 만한 가족 레시피입니다.
Please share a photo of your family with the dish.|Sube una foto de tu familia con el plato.|Carica una foto della famiglia con il piatto.|Ajoutez une photo de famille avec le plat.|家族と料理が一緒に写った写真をどうぞ。|Envie uma foto da família com o prato.|Lade ein Familienfoto mit dem Gericht hoch.|가족과 요리가 함께 나온 사진을 올려 주세요.
Please include any surviving photographic evidence.|Adjunta las pruebas gráficas que se conserven.|Allega le prove fotografiche rimaste.|Joignez les éventuelles photos d’archives.|当時の写真があれば添付してください。|Anexe as provas fotográficas disponíveis.|Bitte vorhandene Bildbeweise beifügen.|남아 있는 사진 자료가 있다면 함께 제출해 주세요.
Please document the scene for further research.|Documenta la escena para futuras investigaciones.|Documenta la scena per ulteriori ricerche.|Documentez la scène pour la suite des recherches.|今後の研究のため現場の記録をお願いします。|Registre a cena para pesquisas futuras.|Bitte die Szene für weitere Studien dokumentieren.|후속 연구를 위해 현장을 기록해 주세요.
Mother’s Day|Día de la Madre|Festa della mamma|Fête des mères|母の日|Dia das Mães|Muttertag|어버이날 · 엄마
Father’s Day|Día del Padre|Festa del papà|Fête des pères|父の日|Dia dos Pais|Vatertag|어버이날 · 아빠
Good Dad Recipes|Recetas de papá · Bien|Ricette di papà · Bene|Recettes de papa · Bien|父のレシピ・善|Receitas do pai · Bem|Papas Rezepte · Gut|아빠 레시피 · 선
Evil Dad Recipes|Recetas de papá · Mal|Ricette di papà · Male|Recettes de papa · Mal|父のレシピ・悪|Receitas do pai · Mal|Papas Rezepte · Böse|아빠 레시피 · 악
Neutral Dad Recipes|Recetas de papá · Neutral|Ricette di papà · Neutrale|Recettes de papa · Neutre|父のレシピ・中立|Receitas do pai · Neutro|Papas Rezepte · Neutral|아빠 레시피 · 중립
Good Mom Recipes|Recetas de mamá · Bien|Ricette di mamma · Bene|Recettes de maman · Bien|母のレシピ・善|Receitas da mãe · Bem|Mamas Rezepte · Gut|엄마 레시피 · 선
Evil Mom Recipes|Recetas de mamá · Mal|Ricette di mamma · Male|Recettes de maman · Mal|母のレシピ・悪|Receitas da mãe · Mal|Mamas Rezepte · Böse|엄마 레시피 · 악
Neutral Mom Recipes|Recetas de mamá · Neutral|Ricette di mamma · Neutrale|Recettes de maman · Neutre|母のレシピ・中立|Receitas da mãe · Neutro|Mamas Rezepte · Neutral|엄마 레시피 · 중립
I agree with this call|Estoy de acuerdo|Concordo|Je suis d’accord|この判定に賛成|Concordo|Ich stimme zu|이 판정에 동의해요
Undo agreement|Retirar mi acuerdo|Ritira consenso|Retirer mon accord|賛成を取り消す|Retirar apoio|Zustimmung zurücknehmen|동의 취소
agree|de acuerdo|concordi|d’accord|人が賛成|de acordo|dafür|명 동의
Save choice|Guardar|Salva|Enregistrer|保存|Salvar|Speichern|저장
Changing alignment clears agreement with the old choice.|Cambiar de bando borra los apoyos anteriores.|Cambiare schieramento cancella i consensi precedenti.|Changer de camp efface les accords précédents.|属性を変えると以前の賛成が消えます。|Mudar de lado apaga os apoios anteriores.|Ein Wechsel löscht bisherige Zustimmungen.|성향을 바꾸면 이전 동의가 삭제됩니다.
The classification changed. Refresh to review.|El bando ha cambiado. Actualiza la página.|Schieramento cambiato. Ricarica la pagina.|Le camp a changé. Actualisez la page.|属性が変わりました。再読み込みしてください。|O lado mudou. Atualize a página.|Zuordnung geändert. Seite neu laden.|성향이 변경됐습니다. 새로고침해 주세요.
""")
)

READING.update(
    labels("""
Hide ingredients on home|Ocultar ingredientes en inicio|Nascondi ingredienti nella home|Masquer des ingrédients à l’accueil|ホームで非表示にする食材|Ocultar ingredientes no início|Zutaten auf der Startseite ausblenden|홈에서 식재료 숨기기
Separate with commas. Clear to reset.|Separa con comas. Borra para restablecer.|Separa con virgole. Cancella per ripristinare.|Séparez par des virgules. Effacez pour réinitialiser.|カンマで区切り、空欄で解除|Separe com vírgulas. Apague para redefinir.|Mit Kommas trennen. Zum Zurücksetzen leeren.|쉼표로 구분하고 비우면 해제됩니다.
e.g. cilantro, beef|p. ej. cilantro, carne de res|es. coriandolo, manzo|ex. coriandre, bœuf|例：パクチー、牛肉|ex. coentro, carne bovina|z. B. Koriander, Rindfleisch|예: 고수, 소고기
Only your home feed. Not an allergy safeguard.|Solo afecta a tu inicio. No protege frente a alergias.|Solo per la tua home. Non protegge dalle allergie.|Uniquement pour votre accueil. Ne protège pas des allergies.|自分のホームのみ。アレルギー対策には使えません。|Só na sua página inicial. Não protege contra alergias.|Nur für deine Startseite. Kein Allergieschutz.|내 홈에만 적용되며 알레르기 예방용이 아닙니다.
Enter up to 20 ingredients, 50 characters each.|Hasta 20 ingredientes de 50 caracteres cada uno.|Massimo 20 ingredienti di 50 caratteri ciascuno.|20 ingrédients maximum, 50 caractères chacun.|20品まで、各50文字以内。|Até 20 ingredientes de 50 caracteres cada.|Maximal 20 Zutaten mit je 50 Zeichen.|최대 20개, 각각 50자 이내입니다.
Recipes using human tissue cannot be saved, even privately.|No se pueden guardar recetas con tejido humano, ni en privado.|Non si possono salvare ricette con tessuti umani, nemmeno in privato.|Les recettes utilisant des tissus humains sont interdites même en privé.|人体組織を使うレシピは非公開でも保存できません。|Receitas com tecido humano não podem ser salvas, nem em privado.|Rezepte mit menschlichem Gewebe können auch privat nicht gespeichert werden.|인체 조직을 쓴 레시피는 비공개로도 저장할 수 없습니다.
Mama’s Recipe does not publish recipes using cat or dog meat. You can keep this recipe private.|Mama’s Recipe no publica recetas con carne de gato o perro. Puedes guardarla en privado.|Mama’s Recipe non pubblica ricette con carne di gatto o cane. Puoi tenerle private.|Mama’s Recipe ne publie pas de recettes à base de viande de chat ou de chien. Vous pouvez garder cette recette privée.|猫肉・犬肉を使うレシピは公開できません。非公開で保存できます。|O Mama’s Recipe não publica receitas com carne de gato ou cachorro. Pode guardar em privado.|Mama’s Recipe veröffentlicht keine Rezepte mit Katzen- oder Hundefleisch. Du kannst das Rezept privat behalten.|고양이나 개의 고기를 사용한 레시피는 공개할 수 없습니다. 비공개로 보관할 수 있습니다.
An ingredient name could mean several things. Check what went in with your family.|Un ingrediente tiene varios significados. Confirma con tu familia qué se usó.|Un ingrediente è ambiguo. Verifica con la famiglia cosa avete usato.|Un nom est ambigu. Vérifiez les ingrédients en famille.|食材名に複数の意味があります。実際に使ったものをご家族と確認してください。|Um ingrediente tem vários sentidos. Confira com a família o que foi usado.|Eine Zutat ist mehrdeutig. Prüft zusammen, was ihr verwendet habt.|재료 이름이 모호해요. 가족과 실제 재료를 확인해 주세요.
I checked the ingredients and the record for accuracy. My family agrees to publish and share under these terms.|He verificado los ingredientes y el contenido. Mi familia acepta publicar y compartir según estas condiciones.|Ho verificato ingredienti e contenuti. La mia famiglia accetta la pubblicazione e condivisione a queste condizioni.|J’ai vérifié les ingrédients et le contenu. Ma famille accepte la publication et le partage selon ces conditions.|食材と内容の正確さを確認し、家族もこの条件での公開と共有に同意しました。|Conferi os ingredientes e o conteúdo. Minha família concorda em publicar e compartilhar nestes termos.|Ich habe Zutaten und Inhalt geprüft. Meine Familie stimmt der Veröffentlichung und Weitergabe zu diesen Bedingungen zu.|재료와 기록이 정확한지 확인했고 가족도 이 조건에 따른 공개와 공유에 동의했습니다.
Check the ingredients in the translation.|Revisa los ingredientes traducidos.|Controlla gli ingredienti tradotti.|Vérifiez la traduction des ingrédients.|翻訳した食材を確認してください。|Verifique os ingredientes traduzidos.|Prüfe die übersetzten Zutaten.|번역된 재료를 확인해 주세요.
Recreations cannot use cat or dog meat.|No se admiten versiones con carne de gato o perro.|Le versioni non possono usare carne di gatto o cane.|Les essais ne peuvent pas utiliser de viande de chat ou de chien.|再現記録に猫肉・犬肉は使用できません。|Não se aceitam versões com carne de gato ou cachorro.|Keine Nachkochberichte mit Katzen- oder Hundefleisch.|재현 기록에 고양이 고기나 개고기는 사용할 수 없습니다.
""")
)

READING.update(
    labels("""
This submission did not pass the community safety check. Please review it.|Revisa el contenido. No ha pasado el control de seguridad.|Controlla il contenuto. Non ha superato la verifica di sicurezza.|Ce contenu n’a pas passé le contrôle de sécurité. Veuillez le vérifier.|安全確認を通過できませんでした。内容をご確認ください。|Revise o conteúdo. Não passou na verificação de segurança.|Bitte prüfe den Beitrag. Die Sicherheitsprüfung war nicht erfolgreich.|안전 검사를 통과하지 못했어요. 내용을 확인해 주세요.
A maintainer needs to check the context.|El equipo debe comprobar el contexto.|Il team deve verificare il contesto.|L’équipe doit vérifier le contexte.|運営が文脈を確認します。|A equipe precisa verificar o contexto.|Das Team prüft den Kontext.|운영진이 맥락을 확인해야 합니다.
This photo cannot be saved. Choose another.|No se puede guardar esta foto. Elige otra.|Questa foto non può essere salvata. Scegline un’altra.|Impossible d’enregistrer cette photo. Choisissez-en une autre.|この写真は保存できません。別の写真を選んでください。|Não é possível salvar esta foto. Escolha outra.|Dieses Foto kann nicht gespeichert werden. Wähle ein anderes.|이 사진은 저장할 수 없습니다. 다른 사진을 선택해 주세요.
""")
)

# Each count is a complete phrase. Keep numerals and counters together in CJK.
READING.update(
    labels("""
Family honors|Orgullo familiar|Orgoglio di famiglia|Fierté de famille|わが家の自慢|Orgulho da família|Familienstolz|우리 집 자랑
See the recipe|Ver receta|Vedi la ricetta|Voir la recette|レシピを見る|Ver receita|Zum Rezept|레시피 보기
Read their letter|Leer su carta|Leggi la lettera|Lire leur lettre|手紙を読む|Ler a carta|Brief lesen|편지 읽기
Your dish made it to another table.|¡Tu plato llegó a otra mesa!|Il tuo piatto è arrivato su un’altra tavola!|Votre plat a rejoint une autre table !|よその食卓にもこの一品が！|Seu prato chegou a outra mesa!|Euer Gericht steht jetzt auch auf einem anderen Tisch!|다른 집 식탁에도 이 요리가 올랐어요!
Show the cook! Someone left a Star.|¡Avísale a quien cocinó! ¡Nos dieron una estrella!|Dillo a chi ha cucinato! È arrivata una stella!|Vite, dites-le en cuisine ! Une étoile !|作った人に知らせよう！星が届いたよ！|Avise quem cozinhou! Ganhamos uma estrela!|Sag in der Küche Bescheid! Ein Stern für euch!|요리한 분께 알려 드려요! 별이 도착했어요!
Read your words of pride to the cook.|Léele tu elogio a quien cocinó.|Leggi il tuo elogio a chi ha cucinato.|Lisez votre compliment à la personne qui a cuisiné.|自慢のひと言を作った人に読んであげよう。|Leia seu elogio para quem cozinhou.|Lies dein Lob der Person vor, die gekocht hat.|요리한 분께 자랑 글을 읽어 드려요.
Look! Another family made it too!|¡Mira! ¡Otra familia también lo preparó!|Guarda! L’ha fatto anche un’altra famiglia!|Regardez ! Une autre famille l’a préparé !|見て！ほかの家でも作ってくれたよ！|Olha! Outra família também fez!|Schau mal! Eine andere Familie hat es nachgekocht!|다른 집에서도 만들어 봤대요!
{n} Star|{n} estrella|{n} stella|{n} étoile|星{n}個|{n} estrela|{n} Stern|별 {n}개
{n} Stars|{n} estrellas|{n} stelle|{n} étoiles|星{n}個|{n} estrelas|{n} Sterne|별 {n}개
{n} successful recreation|{n} preparación con éxito|{n} prova riuscita|{n} recette reproduite avec succès|再現成功{n}回|{n} reprodução bem-sucedida|{n} Mal gelungen|재현 성공 {n}회
{n} successful recreations|{n} preparaciones con éxito|{n} prove riuscite|{n} réalisations réussies|再現成功{n}回|{n} reproduções bem-sucedidas|{n} Mal gelungen|재현 성공 {n}회
{n} country or territory|{n} país o territorio|{n} paese o territorio|{n} pays ou territoire|{n}の国・地域|{n} país ou território|{n} Land oder Gebiet|{n}개 국가·지역
{n} countries or territories|{n} países o territorios|{n} paesi o territori|{n} pays ou territoires|{n}の国・地域|{n} países ou territórios|{n} Länder oder Gebiete|{n}개 국가·지역
Mum, you’re my cover story!|¡Mamá, hoy sales en portada!|Mamma, oggi sei in copertina!|Maman, tu fais la une !|お母さん、今日は表紙を飾ってね！|Mãe, hoje você é capa!|Mama, du bist meine Titelstory!|엄마, 오늘 표지 모델은 엄마야!
Meet the cooks I get to call family.|¡Mira cómo cocina mi familia!|Guarda come cucina la mia famiglia!|Regardez comme on cuisine chez moi !|うちの自慢の料理人たちを見て！|Olha como a minha família cozinha!|Schaut mal, wie gut meine Familie kocht!|우리 집 요리 솜씨 좀 보세요!
From our family to yours.|De nuestra familia a la tuya.|Dalla nostra famiglia alla tua.|De notre famille à la vôtre.|わが家から、あなたの食卓へ。|Da nossa família para a sua.|Von unserer Familie für eure.|우리 집에서 여러분의 식탁으로.
I’ll hold the microphone. You’re the star.|Yo llevo el micro. Tú eres la estrella.|Io tengo il microfono. La star sei tu.|Je tiens le micro. La vedette, c’est toi.|マイクは任せて。主役はお母さん！|Eu seguro o microfone. A estrela é você.|Ich halte das Mikro. Du bist der Star.|마이크는 내가 잡을게. 주인공은 엄마야!
Let’s each interview our family. Who gets the first laugh?|¡Entrevistemos a nuestras familias! ¿Quién consigue la primera risa?|Intervistiamo le nostre famiglie. Chi strappa la prima risata?|Interviewons nos familles. Qui fera rire en premier ?|お互いの家族に取材しよう。先に笑わせるのはどっち？|Vamos entrevistar nossas famílias. Quem arranca a primeira risada?|Wir interviewen unsere Familien. Wer bringt sie zuerst zum Lachen?|각자 가족을 인터뷰해 보자. 누가 먼저 웃길까?
Enjoy the story for free. Try it and write back to the cook.|Lee la historia gratis. ¡Prueba la receta y escribe a quien la preparó!|Leggi la storia gratis. Prova la ricetta e scrivi a chi ha cucinato!|Découvrez gratuitement l’histoire. Essayez la recette et envoyez un petit mot en cuisine !|物語は無料で読めます。作ったら、教えてくれた人にお便りを！|Leia a história grátis. Experimente e escreva para quem cozinhou!|Lies die Geschichte kostenlos. Koch das Gericht nach und schreib der Familie!|이야기를 무료로 읽고 직접 만들어 본 뒤 요리한 분께 편지를 보내세요!
Make an invitation|Crear invitación|Crea invito|Créer une invitation|招待状を作る|Criar convite|Einladung gestalten|초대장 만들기
Make a family card|Crear tarjeta familiar|Crea cartolina di famiglia|Créer une carte de famille|家族カードを作る|Criar cartão da família|Familienkarte erstellen|가족 카드 만들기
Make a recipe card|Crear tarjeta de receta|Crea scheda ricetta|Créer une fiche recette|レシピカードを作る|Criar cartão da receita|Rezeptkarte erstellen|레시피 카드 만들기
Share link ↗|Compartir enlace ↗|Condividi link ↗|Partager le lien ↗|リンクを共有 ↗|Compartilhar link ↗|Link teilen ↗|링크 공유 ↗
Share image ↗|Compartir imagen ↗|Condividi immagine ↗|Partager l’image ↗|画像を共有 ↗|Compartilhar imagem ↗|Bild teilen ↗|이미지 공유 ↗
Card preview|Vista previa|Anteprima|Aperçu de la carte|カードのプレビュー|Prévia do cartão|Kartenvorschau|카드 미리보기
Save image ↓|Guardar imagen ↓|Salva immagine ↓|Enregistrer l’image ↓|画像を保存 ↓|Salvar imagem ↓|Bild speichern ↓|이미지 저장 ↓
You can also press and hold to save.|También puedes mantener pulsada la imagen para guardarla.|Puoi anche tenere premuta l’immagine per salvarla.|Un appui long permet aussi d’enregistrer l’image.|長押しでも保存できます。|Você também pode tocar e segurar para salvar.|Zum Speichern kannst du das Bild auch gedrückt halten.|길게 눌러 저장할 수도 있어요.
Local previews have no public QR code.|La vista local no incluye un QR público.|L’anteprima locale non ha un QR pubblico.|L’aperçu local n’a pas de QR code public.|ローカルプレビューには公開用QRコードがありません。|A prévia local não tem QR público.|Die lokale Vorschau enthält keinen öffentlichen QR-Code.|로컬 미리보기에는 공개 QR 코드가 없어요.
Saved copies remain after withdrawal.|Las copias guardadas no se pueden retirar.|Le copie salvate non si possono ritirare.|Les copies enregistrées ne peuvent pas être retirées.|保存済みの画像は取り消せません。|Não é possível recolher cópias salvas.|Gespeicherte Kopien bleiben erhalten.|저장된 사본은 회수할 수 없어요.
Link copied|Enlace copiado|Link copiato|Lien copié|リンクをコピーしました|Link copiado|Link kopiert|링크를 복사했어요
Press and hold to copy|Mantén pulsado para copiar|Tieni premuto per copiare|Appui long pour copier|長押しでコピー|Toque e segure para copiar|Zum Kopieren gedrückt halten|길게 눌러 복사하세요
Save the image first.|Guarda la imagen primero.|Prima salva l’immagine.|Enregistrez d’abord l’image.|先に画像を保存してください。|Salve a imagem primeiro.|Speichere zuerst das Bild.|먼저 이미지를 저장하세요.
Try again or share the link.|Inténtalo de nuevo o comparte el enlace.|Riprova o condividi il link.|Réessayez ou partagez le lien.|もう一度試すか、リンクを共有してください。|Tente novamente ou compartilhe o link.|Versuch es erneut oder teile den Link.|다시 시도하거나 링크를 공유하세요.
Please refresh to check the latest public version.|Actualiza para ver la última versión pública.|Aggiorna per vedere l’ultima versione pubblica.|Actualisez pour voir la dernière version publique.|更新して最新の公開版をご確認ください。|Atualize para ver a versão pública mais recente.|Lade die aktuelle öffentliche Version neu.|새로고침해서 최신 공개 버전을 확인하세요.
You can also share from the WeChat menu.|También puedes compartir desde el menú de WeChat.|Puoi condividere anche dal menu di WeChat.|Partage possible via le menu WeChat.|WeChatのメニューからも共有できます。|Você também pode compartilhar pelo menu do WeChat.|Du kannst auch über das WeChat-Menü teilen.|위챗 메뉴에서도 공유할 수 있어요.
Fan poster preview|Vista previa del póster|Anteprima del poster|Aperçu de l’affiche|応援ポスターのプレビュー|Prévia do pôster|Postervorschau|응원 포스터 미리보기
Press and hold to save. Saved copies cannot be recalled.|Mantén pulsado para guardar. Las copias guardadas no se pueden retirar.|Tieni premuto per salvare. Le copie salvate non si possono ritirare.|Appui long pour enregistrer. Les copies enregistrées ne peuvent pas être retirées.|長押しで保存。保存済みの画像は取り消せません。|Toque e segure para salvar. Cópias salvas não podem ser recolhidas.|Zum Speichern gedrückt halten. Gespeicherte Kopien bleiben erhalten.|길게 눌러 저장하세요. 저장된 사본은 회수할 수 없어요.
""")
)

READING.update(
    labels("""
{n} family like|{n} familia dio un me gusta|Piace a {n} famiglia|{n} famille a aimé|{n}家族がいいね|{n} família curtiu|{n} Familie gefällt das|{n}가족이 좋아해요
{n} family likes|{n} familias dieron un me gusta|Piace a {n} famiglie|{n} familles ont aimé|{n}家族がいいね|{n} famílias curtiram|{n} Familien gefällt das|{n}가족이 좋아해요
""")
)

READING.update(
    labels("""
Preview · not shared yet|Vista previa · aún sin compartir|Anteprima · non ancora condivisa|Aperçu · pas encore partagé|プレビュー · 未共有|Prévia · ainda não compartilhada|Vorschau · noch nicht geteilt|미리보기 · 공유 전
The cook|Quien cocinó|Chi ha cucinato|La personne qui a cuisiné|作った人|Quem cozinhou|Wer gekocht hat|요리한 분
Photo terms|Permiso de imagen|Consenso per le foto|Droit à l’image|写真の利用許諾|Uso de imagem|Einwilligung für Fotos|사진 사용 동의
The cook and everyone pictured agree to publish this relationship, quote and chosen photo and allow others to save and share them. Saved copies cannot be recalled.|Quien cocinó y quienes aparecen en la foto aceptan publicar el vínculo, la cita y la foto elegida, y que se guarden y compartan. Las copias guardadas no se pueden retirar.|Chi ha cucinato e le persone ritratte accettano che il rapporto, la citazione e la foto scelta siano pubblicati, salvati e condivisi. Le copie salvate non si possono ritirare.|La personne qui a cuisiné et celles qui figurent sur la photo acceptent la publication du lien entre nous, de la citation et de la photo choisie, ainsi que leur enregistrement et leur partage. Les copies enregistrées ne peuvent pas être retirées.|料理を作った人と写真に写った全員が、続柄・言葉・選んだ写真の公開と保存・共有に同意しています。保存された画像は取り消せません。|Quem cozinhou e as pessoas na foto autorizam a publicação, o salvamento e o compartilhamento do vínculo, da frase e da foto escolhida. Cópias salvas não podem ser recolhidas.|Die Person, die gekocht hat, und alle Abgebildeten sind damit einverstanden, dass die Beziehung, das Zitat und das gewählte Foto veröffentlicht, gespeichert und geteilt werden. Gespeicherte Kopien bleiben erhalten.|요리한 분과 사진 속 모든 분이 관계, 인용문과 선택한 사진의 공개 및 저장과 공유에 동의했어요. 저장된 사본은 회수할 수 없어요.
Confirm and share|Confirmar y compartir|Conferma e condividi|Confirmer et partager|確認して共有|Confirmar e compartilhar|Bestätigen und teilen|확인 후 공유
Make changes|Editar|Modifica|Modifier|修正する|Editar|Bearbeiten|수정하기
""")
)

# Ordinary chat handoff, guest import and private preview.
READING.update(
    labels("""
Interview me in my selected language.|Hazme la entrevista en español desde la primera pregunta.|Fammi l’intervista in italiano fin dalla prima domanda.|Merci de mener cet entretien en français dès la première question.|最初の質問から日本語で取材してください。|Faça a entrevista em português desde a primeira pergunta.|Bitte führe das Interview von der ersten Frage an auf Deutsch.|첫 질문부터 한국어로 인터뷰해 주세요.
Copied · paste in the same chat|Copiado · pega en el mismo chat|Copiato · incolla nella stessa chat|Copié · collez dans le même fil|コピー済み · 元のチャットへ|Copiado · cole no mesmo chat|Kopiert · im selben Chat einfügen|복사 완료 · 같은 대화에 붙여넣기
Language|Idioma|Lingua|Langue|言語|Idioma|Sprache|언어
“Mum, can I be your reporter instead of doing the dishes?”|«Mamá, ¿hoy puedo hacerte una entrevista en vez de lavar los platos?»|«Mamma, oggi posso intervistarti invece di lavare i piatti?»|« Maman, je peux t’interviewer au lieu de faire la vaisselle ? »|「お母さん、今日は皿洗いの代わりに取材してもいい？」|“Mãe, hoje posso entrevistar você em vez de lavar a louça?”|„Mama, darf ich dich heute interviewen, statt abzuspülen?“|“엄마, 오늘은 설거지 대신 인터뷰해도 돼?”
What should I ask first?|¿Qué pregunto primero?|Da che domanda inizio?|Par quoi commencer ?|最初に何を聞こう？|O que pergunto primeiro?|Was frage ich zuerst?|뭐부터 물어볼까요?
No need to edit the formatting.|No hace falta cambiar el formato.|Non serve cambiare il formato.|Inutile de modifier la mise en forme.|書式はそのままで大丈夫です。|Não precisa mudar o formato.|Du musst nichts umformatieren.|형식을 바꿀 필요 없어요.
Or choose its document (up to 500 KB)|O elige el archivo (máx. 500 KB)|Oppure scegli il file (max 500 KB)|Ou choisissez le fichier (500 Ko max.)|またはファイルを選ぶ（500 KBまで）|Ou escolha o arquivo (até 500 KB)|Oder Datei auswählen (bis 500 KB)|또는 파일 선택 (최대 500 KB)
Preview →|Vista previa →|Anteprima →|Aperçu →|プレビュー →|Prévia →|Vorschau →|미리보기 →
Create a family album|Crear un álbum familiar|Crea un album di famiglia|Créer un album de famille|家族のアルバムを作る|Criar um álbum de família|Familienalbum anlegen|가족 앨범 만들기
Prefer to edit by hand?|¿Prefieres editar a mano?|Preferisci scrivere a mano?|Saisir vous-même ?|自分で入力する|Prefere editar à mão?|Lieber selbst eingeben?|직접 입력할까요?
Interview import|Importar entrevista|Importa intervista|Importer un entretien|取材記録の読み込み|Importar entrevista|Interview importieren|인터뷰 가져오기
Cooking notes import|Importar notas de cocina|Importa appunti di cucina|Importer des notes de cuisine|調理記録の読み込み|Importar notas de preparo|Kochnotizen importieren|조리 기록 가져오기
Recipe export|Exportar receta|Esporta ricetta|Exporter la recette|レシピの書き出し|Exportar receita|Rezept exportieren|레시피 내보내기
Open tools and formats|Herramientas y formatos abiertos|Strumenti e formati aperti|Outils et formats ouverts|公開ツールと書式|Ferramentas e formatos abertos|Offene Tools und Formate|공개 도구와 형식
Finally, read your own words of pride to the cook.|Al final, léele tu elogio a quien cocinó.|Alla fine, leggi il tuo elogio a chi ha cucinato.|Pour finir, lisez votre compliment à la personne qui a cuisiné.|最後に、自慢のひと言を本人に読んであげよう。|No fim, leia seu elogio para quem cozinhou.|Lies zum Schluss dein Lob der Person vor, die gekocht hat.|마지막으로 자랑 글을 요리한 분께 읽어 드려요.
Copy correction request|Copiar instrucciones de corrección|Copia richiesta di correzione|Copier la demande de correction|修正依頼をコピー|Copiar pedido de correção|Korrekturanweisung kopieren|수정 요청 복사
Only this instruction is copied, without family data|Solo se copian las instrucciones, sin datos familiares|Solo le istruzioni, senza dati di famiglia|Seule la consigne est copiée, sans données familiales|指示のみをコピーします。家族の情報は含みません。|Só as instruções, sem dados da família|Nur die Anweisung, ohne Familiendaten|가족 정보 없이 지시문만 복사해요
View previous paste|Ver lo que pegaste antes|Vedi il testo incollato prima|Voir le texte collé précédemment|前に貼り付けた内容を見る|Ver o texto colado antes|Zuletzt eingefügten Text ansehen|이전에 붙여넣은 내용 보기
Paste the corrected reply|Pegar la respuesta corregida|Incolla la risposta corretta|Coller la réponse corrigée|修正後の回答を貼り付ける|Colar a resposta corrigida|Korrigierte Antwort einfügen|수정된 답변 붙여넣기
We couldn't read the full draft. Paste the correction request below into your original conversation.|Falta parte del borrador. Pega esta petición de corrección en el chat original.|Non riusciamo a leggere tutta la bozza. Incolla la richiesta di correzione nella chat originale.|Le brouillon est illisible en partie. Collez la demande de correction dans la discussion d’origine.|下書きを読み取れませんでした。下の修正依頼を元のチャットに貼ってください。|Não conseguimos ler o rascunho todo. Cole o pedido de correção na conversa original.|Der Entwurf konnte nicht vollständig gelesen werden. Füge die Korrekturanweisung im bisherigen Chat ein.|초안을 다 읽지 못했어요. 아래 수정 요청을 원래 대화에 붙여넣으세요.
Which one should we save privately?|¿Cuál guardamos en privado?|Quale salviamo in privato?|Lequel enregistrer en privé ?|どちらを非公開で保存しますか？|Qual salvar em privado?|Was möchtest du privat speichern?|어느 쪽을 비공개로 저장할까요?
You’re offline. Stay on this page and save privately when connected.|Sin conexión. Quédate aquí y guarda en privado cuando vuelva la conexión.|Sei offline. Resta qui e salva in privato quando torni online.|Hors ligne. Restez sur cette page et enregistrez en privé une fois en ligne.|オフラインです。このページを閉じずに、接続後に非公開で保存してください。|Você está offline. Fique nesta página e salve em privado quando a conexão voltar.|Du bist offline. Bleib hier und speichere privat, sobald du online bist.|오프라인이에요. 이 페이지를 열어 두고 연결되면 비공개로 저장하세요.
Which one should we preview?|¿Qué quieres previsualizar?|Quale vuoi vedere in anteprima?|Quel aperçu souhaitez-vous voir ?|どちらをプレビューしますか？|Qual prévia você quer ver?|Welche Vorschau möchtest du sehen?|어느 쪽을 미리 볼까요?
Pasted reply|Respuesta pegada|Risposta incollata|Réponse collée|貼り付けた回答|Resposta colada|Eingefügte Antwort|붙여넣은 답변
Selected file|Archivo seleccionado|File selezionato|Fichier sélectionné|選択したファイル|Arquivo selecionado|Ausgewählte Datei|선택한 파일
You’re offline. Stay on this page and preview again when connected.|Sin conexión. Quédate aquí y vuelve a probar cuando tengas conexión.|Sei offline. Resta qui e riprova quando hai la connessione.|Hors ligne. Restez sur cette page et réessayez une fois en ligne.|オフラインです。このページを閉じずに、接続後にもう一度プレビューしてください。|Você está offline. Fique nesta página e tente de novo quando a conexão voltar.|Du bist offline. Bleib hier und versuche es wieder, sobald du online bist.|오프라인이에요. 이 페이지를 열어 두고 연결되면 다시 미리 보세요.
Paste one reply or choose one file, but not both.|Pega una respuesta o elige un archivo. Solo una opción.|Incolla una risposta o scegli un file, non entrambi.|Collez une réponse ou choisissez un fichier, pas les deux.|回答の貼り付けかファイルの選択、どちらか一つにしてください。|Cole uma resposta ou escolha um arquivo, apenas um dos dois.|Füge eine Antwort ein oder wähle eine Datei. Nur eins von beidem.|답변 붙여넣기와 파일 선택 중 하나만 해 주세요.
This exceeds 500 KB. Bring back only the final text draft. Add photos separately.|Supera los 500 KB. Trae solo el texto final. Añade las fotos aparte.|Supera i 500 KB. Importa solo la bozza finale e aggiungi le foto a parte.|Plus de 500 Ko. Gardez le texte final et ajoutez les photos à part.|500 KBを超えています。最後の下書きだけを貼り、写真は別に追加してください。|Passou de 500 KB. Traga só o texto final e adicione as fotos à parte.|Über 500 KB. Füge nur den letzten Textentwurf ein und lade Fotos separat hoch.|500 KB를 넘었어요. 마지막 초안만 붙여넣고 사진은 따로 추가하세요.
This preview is no longer valid. Paste or select the document again.|La vista previa caducó. Vuelve a pegar el texto o elegir el archivo.|Anteprima scaduta. Incolla di nuovo o scegli il file.|Aperçu expiré. Collez à nouveau le texte ou choisissez le fichier.|プレビューの期限が切れました。もう一度貼り付けるか、ファイルを選んでください。|A prévia expirou. Cole de novo ou selecione o arquivo.|Vorschau abgelaufen. Füge den Text erneut ein oder wähle die Datei.|미리보기가 만료됐어요. 다시 붙여넣거나 파일을 선택하세요.
Sign in or start an album|Entrar o crear álbum|Accedi o crea album|Connexion ou nouvel album|ログイン・新規作成|Entrar ou criar álbum|Anmelden oder Album anlegen|로그인 또는 앨범 만들기
Private preview · not saved yet|Vista privada · sin guardar|Anteprima privata · non salvata|Aperçu privé · non enregistré|自分だけのプレビュー · 未保存|Prévia privada · não salva|Private Vorschau · ungespeichert|나만 보는 미리보기 · 저장 전
An unnamed family dish|Plato familiar sin nombre|Piatto di famiglia senza nome|Plat de famille sans nom|まだ名前のない家の味|Prato da família sem nome|Familiengericht ohne Namen|이름 없는 우리 집 요리
Save separately in the private album|Guardar aparte en el álbum privado|Salva a parte nell’album privato|Enregistrer à part dans l’album privé|非公開アルバムに別途保存|Salvar à parte no álbum privado|Separat im privaten Album speichern|비공개 앨범에 따로 저장
Save privately today and ask about these next time.|Guárdalo en privado y pregunta por esto otro día.|Salva in privato e chiedi questi dettagli la prossima volta.|Gardez cette page en privé et posez ces questions une autre fois.|今日は非公開で保存して、続きはまた今度。|Salve em privado e pergunte sobre isso depois.|Speichere privat und frag beim nächsten Mal nach.|오늘은 비공개로 저장하고 다음에 물어보세요.
Read it back to the cook|Léeselo a quien cocinó|Rileggi a chi ha cucinato|Relisez la recette à la personne qui a cuisiné|作った人に読み聞かせよう|Leia para quem cozinhou|Lies es der Person vor, die gekocht hat|요리한 분께 읽어 드려요
Look for misidentified bottles, guessed quantities or actions the cook never mentioned.|Comprueba si la IA confundió algún frasco, adivinó cantidades o añadió pasos.|Controlla se l’IA ha confuso le bottiglie, inventato dosi o aggiunto passaggi.|Vérifiez si l’IA a confondu des bouteilles, inventé des quantités ou ajouté des gestes.|AIが瓶を取り違えたり、分量や手順を勝手に足したりしていないか確かめてください。|Veja se a IA confundiu frascos, inventou quantidades ou acrescentou etapas.|Prüfe, ob die KI Flaschen verwechselt, Mengen geraten oder Schritte erfunden hat.|AI가 병을 잘못 알아보거나 양과 단계를 지어내지 않았는지 확인하세요.
Import a corrected reply|Importar la respuesta corregida|Importa la risposta corretta|Importer la réponse corrigée|修正した回答を取り込む|Importar a resposta corrigida|Korrigierte Antwort importieren|수정한 답변 가져오기
Want to keep this page?|¿Quieres guardar esta página?|Vuoi tenere questa pagina?|Garder cette page ?|このページを残しますか？|Quer guardar esta página?|Diese Seite behalten?|이 페이지를 남길까요?
This preview isn’t saved. Continue within 30 minutes without pasting again. After signing in, you can add a photo and your own words before saving privately.|Aún no se ha guardado. Continúa en 30 minutos sin volver a pegar. Al entrar podrás añadir una foto y tus palabras antes de guardar en privado.|Anteprima non salvata. Continua entro 30 minuti senza incollare di nuovo. Dopo l’accesso puoi aggiungere una foto e le tue parole prima di salvare in privato.|Aperçu non enregistré. Continuez dans les 30 minutes sans rien recoller. Après connexion, ajoutez une photo et vos mots avant de sauvegarder en privé.|まだ保存されていません。30分以内なら貼り直さずに続けられます。ログイン後、写真と自分の言葉を添えて非公開で保存できます。|Ainda não foi salva. Continue em até 30 minutos sem colar de novo. Entre para adicionar uma foto e suas palavras antes de salvar em privado.|Noch nicht gespeichert. Innerhalb von 30 Minuten kannst du ohne erneutes Einfügen fortfahren. Nach der Anmeldung kannst du ein Foto und eigene Worte hinzufügen und privat speichern.|아직 저장되지 않았어요. 30분 이내에는 다시 붙여넣지 않아도 돼요. 로그인 후 사진과 직접 쓴 글을 넣고 비공개로 저장할 수 있어요.
Create album and continue|Crear álbum y continuar|Crea album e continua|Créer l’album et continuer|アルバムを作って続ける|Criar álbum e continuar|Album anlegen und weiter|앨범 만들고 계속
Sign in to my album|Entrar en mi álbum|Accedi al mio album|Ouvrir mon album|アルバムにログイン|Entrar no meu álbum|Bei meinem Album anmelden|내 앨범 로그인
Connection failed. Tap to retry|Sin conexión. Toca para reintentar|Connessione non riuscita. Tocca per riprovare|Connexion impossible. Touchez pour réessayer|接続できません。タップして再試行|Falha na conexão. Toque para tentar novamente|Keine Verbindung. Zum Wiederholen tippen|연결 실패. 눌러서 다시 시도하세요
Continue reviewing|Seguir revisando|Continua la verifica|Continuer la vérification|確認を続ける|Continuar a revisão|Weiter prüfen|계속 확인하기
Sign in and continue|Entrar y continuar|Accedi e continua|Se connecter et continuer|ログインして続ける|Entrar e continuar|Anmelden und weiter|로그인하고 계속
My family authorized me to manage this album. I accept the|Mi familia me autorizó a gestionar el álbum. Acepto|La mia famiglia mi ha autorizzato a gestire l’album. Accetto|Ma famille m’autorise à gérer cet album. J’accepte|家族から管理を任されました。以下を読み、同意します。|Minha família me autorizou a cuidar do álbum. Aceito|Meine Familie hat mir die Verwaltung erlaubt. Ich akzeptiere|가족에게 앨범 관리 허락을 받았으며 다음 내용에 동의합니다.
Terms and Privacy Policy|Condiciones y política de privacidad|Termini e informativa sulla privacy|les conditions et la politique de confidentialité|利用規約とプライバシーポリシー|Termos e política de privacidade|Nutzungsbedingungen und Datenschutzrichtlinie|이용약관 및 개인정보 처리방침
Family location is public and used for distance estimates and fan club totals.|La ubicación familiar es pública y se usa para estimar distancias y elaborar estadísticas del club.|La zona della famiglia è pubblica e serve per stimare le distanze e le statistiche del fan club.|La région de la famille est publique et sert aux estimations de distance et aux statistiques du fan-club.|家族の地域は公開され、距離の目安やファンクラブの集計に使われます。|A região da família é pública e usada para estimar distâncias e calcular os totais do fã-clube.|Die Region der Familie ist öffentlich. Sie dient zur Entfernungsschätzung und für die Fanclub-Statistik.|가족 지역은 공개되며 거리 추정과 팬클럽 통계에 쓰여요.
dish name|nombre del plato|nome del piatto|nom du plat|料理名|nome do prato|Gericht|요리 이름
cook’s name|nombre de quien cocina|nome di chi cucina|nom de la personne en cuisine|作った人の名前|nome de quem cozinha|Name der kochenden Person|요리한 분의 이름
language|idioma|lingua|langue|言語|idioma|Sprache|언어
family provenance|procedencia familiar|provenienza della famiglia|origine familiale|家族のルーツ|origem da família|Herkunft der Familie|가족의 전승 지역
an ingredient or a cooking detail|un ingrediente o detalle de preparación|un ingrediente o dettaglio di preparazione|un ingrédient ou un détail de préparation|材料か作り方の一部|um ingrediente ou detalhe do preparo|eine Zutat oder ein Kochdetail|식재료 또는 조리 방법
first-level region|provincia o estado|provincia o stato|province ou État|都道府県・州など|estado ou província|Provinz oder Bundesland|시·도 또는 주
""")
)

READING.update(
    labels("""
LUNAR NEW YEAR　/　KITCHEN REPORTER|Año Nuevo lunar · Reportaje en la cocina|Capodanno lunare · Inviati in cucina|Nouvel An lunaire · Reportage en cuisine|春節 · 台所の記者|Ano-Novo Lunar · Repórter na cozinha|Mondneujahr · Küchenreportage|설날 · 주방 기자
“Mum, who in our family always grabs the first bite?”|«Mamá, ¿quién prueba siempre el primer bocado?»|«Mamma, chi si prende sempre il primo boccone?»|« Maman, qui se sert toujours en premier chez nous ? »|「お母さん、うちで真っ先に箸を伸ばすのは誰？」|“Mãe, quem sempre dá a primeira garfada?”|„Mama, wer greift bei uns immer zuerst zu?“|“엄마, 우리 집에서 누가 제일 먼저 한입 먹어?”
“If this dish had a fan club, who’d be first in line?”|«Si este plato tuviera un club de fans, ¿quién se apuntaría primero?»|«Se questo piatto avesse un fan club, chi si iscriverebbe per primo?»|« Si ce plat avait un fan-club, qui serait en tête de la file ? »|「この料理のファンクラブ、会員第1号は誰だと思う？」|“Se esse prato tivesse um fã-clube, quem entraria primeiro?”|„Wer wäre das erste Mitglied im Fanclub für dieses Gericht?“|“이 요리에 팬클럽이 생기면 누가 1호 팬일까?”
“I’d know yours with my eyes closed. What gives it away?”|«Reconocería el tuyo a ciegas. ¿Qué lo delata?»|«Lo riconoscerei a occhi chiusi. Da cosa si capisce che è tuo?»|« Je reconnaîtrais ton plat les yeux fermés. Qu’est-ce qui te trahit ? »|「目をつぶっても分かるよ。どこで分かると思う？」|“Reconheço o seu de olhos fechados. O que entrega?”|„Ich erkenne deins mit geschlossenen Augen. Was verrät dich?“|“눈 감고도 엄마가 만든 걸 알아. 어떻게 아는 걸까?”
“What’s the silliest thing I did as a kid to get another bite?”|«¿Qué travesura hacía de peque para conseguir otro bocado?»|«Che buffonata facevo da giovane per avere un altro boccone?»|« Quelle bêtise je faisais pour avoir une bouchée de plus ? »|「子どもの頃、もう一口欲しくてどんないたずらした？」|“Que bobagem eu fazia na infância pra ganhar mais um pedaço?”|„Was habe ich als Kind angestellt, um noch einen Bissen zu bekommen?“|“나 어릴 때 한입 더 먹으려고 무슨 엉뚱한 짓을 했어?”
“Who got the first taste when you learned this dish? What did they say?”|«¿Quién lo probó la primera vez? ¿Qué te dijo?»|«Chi l’ha assaggiato la prima volta? Che cosa ha detto?»|« Qui a goûté la première fois ? Qu’est-ce qu’on t’a dit ? »|「初めて作ったとき、誰が食べたの？何て言ってた？」|“Quem provou na primeira vez? O que disse?”|„Wer durfte es beim ersten Mal probieren? Was hieß es da?“|“처음 만들었을 때 누가 먹어 봤어? 뭐라고 했어?”
“That move was brilliant! Could I see the slow-motion replay?”|«¡Qué movimiento! ¿Me lo repites a cámara lenta?»|«Che mossa! Me la rifai al rallentatore?»|« Quel geste ! Tu me le refais au ralenti ? »|「今のかっこいい！もう一回スローで見せて？」|“Que movimento! Repete em câmera lenta?”|„Das sah toll aus! Noch mal in Zeitlupe?“|“방금 진짜 멋졌다! 슬로 모션으로 한 번 더 보여 줄래?”
Another question ↻|Otra pregunta ↻|Altra domanda ↻|Autre question ↻|別の質問 ↻|Outra pergunta ↻|Andere Frage ↻|다른 질문 ↻
Book the chef.|Pide una cita.|Prenota l’intervista.|Prenez rendez-vous.|まずは取材のお願い。|Marque a entrevista.|Frag zuerst nach.|먼저 섭외해요.
“Can I interview you? I want to show the world what you can do.” Dad, Grandpa or Gran can take the spotlight too. Just talking is lovely. Ask before recording or sharing anything with AI.|«¿Te puedo entrevistar? ¡Quiero presumir de ti ante el mundo!» También puede ser papá, el abuelo o la abuela. Basta con charlar. Pide permiso antes de grabar o compartir con la IA.|«Posso intervistarti? Voglio far vedere al mondo quanto sei in gamba!» Anche papà o i nonni possono essere protagonisti. Basta parlare. Chiedi il permesso prima di registrare o condividere con l’IA.|« Je peux t’interviewer ? Je veux montrer ton talent au monde entier ! » Papa ou les grands-parents aussi peuvent être à l’honneur. Discuter suffit. Demandez la permission avant d’enregistrer ou de partager avec l’IA.|「この腕前を世界に自慢したい！取材していい？」お父さんや祖父母も主役に。話すだけでも十分。録音や撮影、AIへの共有は先に許可を。|“Posso entrevistar você? Quero mostrar seu talento ao mundo!” Vale chamar o pai ou os avós também. Só conversar já é ótimo. Peça permissão antes de gravar ou compartilhar com a IA.|„Darf ich dich interviewen? Die ganze Welt soll sehen, was du kannst!“ Auch Papa, Opa oder Oma können mitmachen. Reden allein reicht. Frag vor Aufnahmen und vor dem Teilen mit der KI um Erlaubnis.|“인터뷰해도 돼? 전 세계에 솜씨를 자랑하고 싶어!” 아빠나 할아버지, 할머니도 주인공이 될 수 있어요. 수다만 떨어도 좋아요. 촬영이나 녹음, AI 공유 전에는 꼭 허락을 구하세요.
Beginners ask the best questions.|Pregunta sin miedo.|Chiedi senza paura.|Osez les questions de débutant.|初心者だから聞けること。|Pergunte sem medo.|Anfänger fragen am besten.|초보라서 더 잘 물어봐요.
“When you say a little, do you mean your little or my little?” Ask for a demonstration. Point to unfamiliar bottles. Keep her exact words if nothing was measured.|«¿Un poquito tuyo o un poquito mío?» Pide que te enseñe. Señala los frascos que no conozcas. Si no hubo medidas, conserva sus palabras.|«Un po’ secondo te o secondo me?» Chiedi di vedere. Indica le bottiglie sconosciute. Se non si misura, conserva le parole esatte.|« Un peu comme toi ou comme moi ? » Demandez à voir. Montrez les bouteilles inconnues. Sans mesure, gardez les mots exacts.|「ちょっとって、私のちょっとと同じ？」実演をお願いして、分からない瓶は指さして聞こう。量っていなければ言葉のままで。|“Um pouquinho seu ou um pouquinho meu?” Peça uma demonstração. Aponte os frascos desconhecidos. Se ninguém mediu, mantenha as palavras exatas.|„Ein bisschen nach deinem Maß oder nach meinem?“ Lass es dir zeigen. Frag nach unbekannten Flaschen. Wenn nichts abgemessen wurde, bleib beim Wortlaut.|“조금이 엄마 기준이야, 내 기준이야?” 직접 보여 달라고 해 보세요. 모르는 병은 가리키며 물어보고, 재지 않았다면 말 그대로 남겨요.
Ask for a slow-motion replay.|Pide cámara lenta.|Chiedi il replay al rallentatore.|Demandez le ralenti.|スローでもう一度。|Peça câmera lenta.|Noch mal in Zeitlupe.|슬로 모션을 부탁해요.
“How did you know when to stop?” Let the cook describe the colour, sound or feel. If dinner is ready, put down the phone and eat!|«¿Cómo supiste cuándo parar?» Pregunta por el color, el sonido o el tacto. Si ya está la cena, ¡suelta el móvil y a comer!|«Come hai capito quando fermarti?» Chiedi del colore, del suono o della consistenza. Se è pronto, posa il telefono e mangia!|« Comment tu sais quand t’arrêter ? » Parlez de couleur, de bruit, de texture. À table ? Posez le téléphone et régalez-vous !|「どこで止めどきが分かったの？」色や音、手触りの話を聞こう。できたらスマホを置いて、いただきます！|“Como soube a hora de parar?” Pergunte sobre cor, som ou textura. Ficou pronto? Largue o celular e vá comer!|„Woher weißt du, wann es reicht?“ Frag nach Farbe, Geräusch oder Gefühl. Essen fertig? Handy weg und guten Appetit!|“언제 멈춰야 하는지 어떻게 알아?” 색이나 소리, 촉감을 물어보세요. 다 됐다면 휴대폰은 내려놓고 맛있게 먹어요!
Read the compliment aloud.|Lee tu elogio en voz alta.|Leggi il complimento ad alta voce.|Lisez le compliment à voix haute.|自慢の言葉を声に出して。|Leia o elogio em voz alta.|Lies dein Lob laut vor.|칭찬을 소리 내 읽어 드려요.
Let the cook choose a name and photo and check your story. Keep it in the family or, with their blessing, show the world.|Que elija el nombre y la foto y revise la historia. Guárdala en familia o, con su permiso, enséñasela al mundo.|Lascia scegliere il nome e la foto e fai controllare il racconto. Tienilo in famiglia o, con il permesso di chi ha cucinato, mostralo al mondo.|Laissez la personne choisir son nom et sa photo et vérifier le récit. Gardez-le en famille ou, avec son accord, partagez-le avec le monde.|名前と写真を本人に選んでもらい、内容も確認しよう。家族だけで楽しんでも、許可をもらって世界に見せても。|Deixe a pessoa escolher o nome e a foto e conferir a história. Guarde em família ou, com permissão, mostre ao mundo.|Lass die Person Namen und Foto wählen und deine Geschichte prüfen. Behaltet sie für euch oder zeigt sie mit Zustimmung der Welt.|이름과 사진은 직접 고르게 하고 내용도 확인해 달라고 해요. 가족끼리 간직해도 좋고, 허락하면 세상에 보여 주세요.
""")
)

# The record, cover photo and memories have separate visibility decisions.
READING.update(
    labels("""
Community & appeals|Comunidad y apelaciones|Comunità e ricorsi|Communauté et recours|コミュニティと異議申し立て|Comunidade e recursos|Community und Einsprüche|커뮤니티 및 이의 신청
Report status|Estado de la denuncia|Stato segnalazione|Suivi du signalement|通報状況|Status da denúncia|Meldestatus|신고 상태
Keep privately|En privado|In privato|En privé|非公開で保存|Em privado|Privat speichern|비공개 저장
Your album is open. Check the page and save it below.|Ya tienes el álbum abierto. Revisa la página y guárdala abajo.|Album aperto. Controlla la pagina e salvala qui sotto.|Album ouvert. Relisez la page et enregistrez-la en bas.|アルバムを開きました。内容を確認して下のボタンで保存してください。|Álbum aberto. Confira a página e salve abaixo.|Dein Album ist offen. Prüfe die Seite und speichere sie unten.|앨범을 열었어요. 내용을 확인한 뒤 아래에서 저장하세요.
Only tick verified details you want on the poster.|Marca solo los detalles confirmados que quieras en el cartel.|Spunta solo i dettagli verificati che vuoi sul poster.|Cochez uniquement les détails vérifiés à mettre sur l’affiche.|確認済みでポスターに載せたいものだけ選んでください。|Marque só os detalhes confirmados que quiser no pôster.|Wähle nur bestätigte Details für das Poster aus.|확인한 내용 중 포스터에 넣고 싶은 것만 선택하세요.
Festivals or topics · optional|Fiestas o temas · opcional|Feste o temi · facoltativo|Fêtes ou thèmes · facultatif|行事・テーマ（任意）|Festas ou temas · opcional|Feste oder Themen · optional|명절·주제 (선택)
Festivals or topics · separate with commas|Fiestas o temas separados por comas|Feste o temi separati da virgole|Fêtes ou thèmes séparés par des virgules|行事・テーマをカンマで区切って入力|Festas ou temas separados por vírgulas|Feste oder Themen mit Komma trennen|명절이나 주제를 쉼표로 구분하세요
These tags will be searchable when you publish.|Al publicar, se podrá buscar por estas etiquetas.|Dopo la pubblicazione si potrà cercare per tag.|Ces mots-clés seront recherchables après publication.|公開後はこのタグで検索できます。|Após publicar, será possível buscar por essas etiquetas.|Nach der Veröffentlichung kann man nach diesen Tags suchen.|공개하면 이 태그로 검색할 수 있어요.
What do you call them?|¿Cómo le llamas?|Come chiami questa persona?|Comment l’appelez-vous ?|いつも何と呼んでいますか？|Como você chama essa pessoa?|Wie nennst du diese Person?|평소에 뭐라고 부르세요?
Lunar New Year, Christmas…|Año Nuevo lunar, Navidad…|Capodanno lunare, Natale…|Nouvel An lunaire, Noël…|旧正月, クリスマス…|Ano-Novo Lunar, Natal…|Mondneujahr, Weihnachten…|설날, 크리스마스…
Up to 8 tags, 50 characters each.|Hasta 8 etiquetas de 50 caracteres cada una.|Fino a 8 tag di 50 caratteri ciascuno.|8 mots-clés maximum, 50 caractères chacun.|タグは8個まで、各50文字以内です。|Até 8 etiquetas de 50 caracteres cada.|Bis zu 8 Tags mit je 50 Zeichen.|태그는 최대 8개, 각각 50자까지예요.
Try a comic cover|Probar portada de cómic|Prova la copertina a fumetti|Essayer une couverture BD|マンガ風にしてみる|Testar capa de quadrinhos|Comic-Cover ausprobieren|만화 표지 만들기
First download up to about 17.5 MB|Primera descarga de hasta 17,5 MB aprox.|Primo download fino a circa 17,5 MB|Premier téléchargement jusqu’à environ 17,5 Mo|初回ダウンロードは最大約17.5 MB|Primeiro download de até cerca de 17,5 MB|Erster Download bis ca. 17,5 MB|첫 다운로드 최대 약 17.5 MB
Comic cover|Portada de cómic|Copertina a fumetti|Couverture BD|マンガ風|Capa em quadrinhos|Comic-Cover|만화 표지
Original photo|Foto original|Foto originale|Photo d’origine|元の写真|Foto original|Originalfoto|원래 사진
Warm print, keep unfiltered compressed copy|Tonos cálidos · conservar copia comprimida sin filtro|Toni caldi · conserva la copia compressa senza filtro|Tons chauds · garder la copie compressée sans filtre|暖色仕上げ・加工前の圧縮版も保存|Tons quentes · manter cópia comprimida sem filtro|Warme Farben · komprimierte Kopie ohne Filter behalten|따뜻한 색감 · 필터 없는 압축본도 보관
Leave out the previous photo|No usar la foto anterior|Non usare la foto precedente|Retirer la photo précédente|前の写真を使わない|Não usar a foto anterior|Vorheriges Foto weglassen|이전 사진 제외
I have permission from the photographer and everyone pictured to save this photo privately|Quien tomó la foto y quienes aparecen en ella me permiten guardarla en privado.|Chi ha scattato la foto e tutte le persone ritratte mi autorizzano a salvarla in privato.|La personne qui a pris la photo et toutes les personnes qui y figurent m’autorisent à la conserver en privé.|撮影者と写っている全員から、非公開で保存する許可を得ています。|Quem tirou a foto e todas as pessoas retratadas autorizaram que eu a guarde em privado.|Die Person hinter der Kamera und alle Abgebildeten erlauben mir, das Foto privat zu speichern.|촬영자와 사진에 나온 모든 분께 비공개 저장 동의를 받았어요.
Please obtain permission first|Pide permiso primero.|Chiedi prima il permesso.|Demandez d’abord l’autorisation.|先に許可を得てください。|Peça permissão primeiro.|Bitte zuerst um Erlaubnis.|먼저 동의를 받아 주세요.
Save privately and review →|Guardar en privado y revisar →|Salva in privato e verifica →|Enregistrer en privé et vérifier →|非公開で保存して確認 →|Salvar em privado e conferir →|Privat speichern und prüfen →|비공개로 저장하고 확인 →
private|privada|privata|privée|非公開|privada|privat|비공개
Private · manager only|Privada · solo para quien gestiona el álbum|Privata · solo per chi gestisce l’album|Privée · gestionnaire uniquement|非公開・管理者のみ|Privada · só para quem administra|Privat · nur für die Albumverwaltung|비공개 · 관리자만
Review & publish|Revisar y publicar|Verifica e pubblica|Vérifier et publier|確認して公開|Conferir e publicar|Prüfen und veröffentlichen|확인 후 공개
Family memories · write or add photos|Recuerdos · escribir o añadir fotos|Ricordi · scrivi o aggiungi foto|Souvenirs · écrire ou ajouter des photos|家族の思い出・文章や写真を追加|Memórias · escrever ou adicionar fotos|Erinnerungen · Text oder Fotos hinzufügen|가족의 추억 · 글이나 사진 추가
Your cover is private. Preview and share it separately in the album.|La portada es privada. Puedes verla y compartirla aparte en el álbum.|La copertina è privata. Puoi vederla e condividerla a parte nell’album.|Couverture privée. Consultez-la et partagez-la séparément dans l’album.|表紙は非公開です。アルバムで確認し、個別に公開できます。|A capa é privada. Confira e compartilhe separadamente no álbum.|Dein Titelbild ist privat. Im Album kannst du es ansehen und separat teilen.|표지는 비공개예요. 앨범에서 확인하고 따로 공개할 수 있어요.
Unfiltered compressed photo|Foto comprimida sin filtro|Foto compressa senza filtro|Photo compressée sans filtre|フィルターなしの圧縮写真|Foto comprimida sem filtro|Komprimiertes Foto ohne Filter|필터 없는 압축 사진
Saved privately. Before publishing, ask about|Guardada en privado. Antes de publicar, pregunta por|Salvata in privato. Prima di pubblicare chiedi|Enregistrée en privé. À demander avant publication|非公開で保存しました。公開前に確認すること|Salva em privado. Antes de publicar, pergunte sobre|Privat gespeichert. Vor dem Veröffentlichen noch klären|비공개로 저장했어요. 공개 전에 물어볼 내용
Update the whole document|Actualizar la receta completa|Aggiorna la ricetta completa|Mettre à jour toute la recette|レシピ全体を更新|Atualizar a receita inteira|Ganzes Rezept aktualisieren|레시피 전체 업데이트
Update from a document|Actualizar|Aggiorna|Mettre à jour|更新|Atualizar|Aktualisieren|업데이트
Read it back together|Repasad la receta en familia|Rileggete insieme|Relisez en famille|家族と一緒に確認|Confiram em família|Gemeinsam durchgehen|가족과 함께 확인해요
Family Share / 1|Acuerdo para compartir|Regole di condivisione|Règles de partage|共有の約束|Regras de compartilhamento|Regeln zum Teilen|공유 약속
View full photo|Ver foto completa|Vedi foto intera|Voir la photo entière|写真全体を見る|Ver foto inteira|Ganzes Foto ansehen|사진 전체 보기
Share this cover photo too|Publicar también esta foto de portada|Pubblica anche questa foto di copertina|Publier aussi cette photo de couverture|この表紙写真も公開する|Publicar também esta foto de capa|Dieses Titelbild ebenfalls veröffentlichen|이 표지 사진도 공개
Private unless checked. Visible across versions once shared. Withdraw in the album.|Si no marcas la casilla, seguirá privada. Al publicarla se verá en todas las versiones. Retírala en el álbum.|Resta privata se non spunti la casella. Una volta pubblicata sarà visibile in tutte le versioni. Ritirala dall’album.|Sans coche, elle reste privée. Une fois publiée, elle sera visible dans toutes les versions. Retirez-la dans l’album.|選択しなければ非公開です。公開すると各版で表示されます。取り消しはアルバムから。|Sem marcar, fica privada. Ao publicar, aparece em todas as versões. Retire no álbum.|Ohne Häkchen bleibt es privat. Nach Freigabe ist es in allen Versionen sichtbar. Im Album kannst du die Freigabe widerrufen.|선택하지 않으면 비공개예요. 공개하면 모든 버전에 표시되며 앨범에서 공개를 취소할 수 있어요.
I have permission from the photographer, everyone pictured and guardians where required to upload, display and share these photos publicly on Mama’s Recipe.|Tengo permiso de quien tomó las fotos, de todas las personas retratadas y, cuando corresponde, de sus tutores para subirlas, mostrarlas y compartirlas públicamente en Mama’s Recipe.|Ho il permesso di chi ha scattato le foto, delle persone ritratte e, quando necessario, dei tutori per caricarle, mostrarle e condividerle pubblicamente su Mama’s Recipe.|J’ai l’autorisation des photographes, de toutes les personnes représentées et, si nécessaire, des responsables légaux pour mettre en ligne, afficher et partager publiquement ces photos sur Mama’s Recipe.|Mama’s Recipe への写真のアップロード、公開、共有について、撮影者と写っている全員、必要な場合は保護者からも許可を得ています。|Tenho autorização de quem tirou as fotos, de todas as pessoas retratadas e, quando necessário, dos responsáveis legais para enviar, exibir e compartilhar publicamente estas fotos no Mama’s Recipe.|Ich habe die Erlaubnis der Fotografierenden, aller Abgebildeten und, wo nötig, der Erziehungsberechtigten, diese Fotos auf Mama’s Recipe hochzuladen, öffentlich zu zeigen und zu teilen.|Mama’s Recipe에 사진을 올리고 공개적으로 표시하고 공유하기 위해 촬영자와 사진에 나온 모든 분, 필요시 보호자의 동의를 받았어요.
This photo is already public. Withdraw it separately in the album.|Esta foto ya es pública. Retírala por separado en el álbum.|Questa foto è già pubblica. Ritirala separatamente nell’album.|Cette photo est déjà publique. Retirez-la séparément dans l’album.|この写真は公開済みです。アルバムで個別に取り消せます。|A foto já é pública. Retire separadamente no álbum.|Dieses Foto ist bereits öffentlich. Widerrufe die Freigabe separat im Album.|이미 공개된 사진이에요. 앨범에서 따로 공개를 취소하세요.
Publish for other families|Publicar para otras familias|Pubblica per le altre famiglie|Publier pour les autres familles|ほかの家族に公開|Publicar para outras famílias|Für andere Familien veröffentlichen|다른 가족에게 공개
Withdraw recipes only · shared memories stay visible|Retirar recetas · los recuerdos compartidos seguirán visibles|Ritira le ricette · i ricordi condivisi restano visibili|Retirer les recettes · les souvenirs partagés restent visibles|レシピのみ非公開にする・共有済みの思い出は公開のまま|Retirar receitas · memórias compartilhadas continuam visíveis|Rezepte zurückziehen · geteilte Erinnerungen bleiben sichtbar|레시피만 비공개로 · 공개한 추억은 계속 표시
Published|Publicada|Pubblicata|Publiée|公開しました|Publicada|Veröffentlicht|공개했어요
Share|Compartir|Condividi|Partager|共有|Compartilhar|Teilen|공유
""")
)

READING.update(
    labels("""
Learned a little more?|¿Algo nuevo?|Novità in cucina?|Du nouveau ?|新しい発見は？|Alguma novidade?|Etwas Neues erfahren?|새로 알게 된 게 있나요?
Download previous version|Descargar versión anterior|Scarica la versione precedente|Télécharger la version précédente|前の版をダウンロード|Baixar versão anterior|Vorige Version herunterladen|이전 버전 다운로드
Pick up where you left off|Retoma la conversación|Riprendi da dove eri|Reprendre la conversation|前回の続きから|Continue de onde parou|Da weitermachen, wo du aufgehört hast|지난 이야기 이어가기
Add updates in the same chat, then choose “Organize recipe”. For a new chat, include the previous notes.|Añade lo nuevo al mismo chat y pulsa «Organizar receta». En un chat nuevo, incluye las notas anteriores.|Aggiungi le novità nella stessa chat e scegli «Organizza ricetta». Per una nuova chat, includi gli appunti precedenti.|Ajoutez les nouveautés dans le même fil, puis choisissez « Organiser la recette ». Pour un nouveau fil, joignez les notes précédentes.|同じチャットで続きを話し、「レシピをまとめる」を選んでください。新しいチャットには前回のメモを添えてください。|Acrescente as novidades no mesmo chat e escolha “Organizar receita”. Em um novo chat, inclua as notas anteriores.|Ergänze im selben Chat die neuen Angaben und wähle „Rezept ordnen“. Nimm in einen neuen Chat die bisherigen Notizen mit.|기존 대화에 내용을 추가한 뒤 ‘레시피 정리’를 선택하세요. 새 대화라면 지난 기록을 함께 보내세요.
Check the included notes|Revisar las notas incluidas|Controlla gli appunti inclusi|Vérifier les notes incluses|含まれるメモを確認|Conferir as notas incluídas|Enthaltene Notizen prüfen|포함된 기록 확인
Ask your family first. Only the notes above and interview instructions are copied. Photos, memories, pride, letters and translations stay out. Check names and locations before pasting into another service.|Pide permiso a tu familia. Solo se copian las notas de arriba y las instrucciones. Se excluyen fotos, recuerdos, elogios, cartas y traducciones. Revisa nombres y lugares antes de pegarlos en otro servicio.|Chiedi prima alla famiglia. Si copiano solo gli appunti qui sopra e le istruzioni, senza foto, ricordi, elogi, lettere o traduzioni. Verifica nomi e luoghi prima di incollare altrove.|Demandez l’accord de votre famille. Seules les notes ci-dessus et les consignes seront copiées, sans photos, souvenirs, éloges, lettres ni traductions. Vérifiez les noms et lieux avant de coller ailleurs.|まず家族に確認してください。コピーするのは上のメモと取材の指示だけです。写真、思い出、自慢の言葉、手紙、訳文は含みません。外部サービスに貼る前に名前や地名を確認してください。|Peça permissão à família. Só copiamos as notas acima e as instruções, sem fotos, memórias, elogios, cartas ou traduções. Confira nomes e locais antes de colar em outro serviço.|Frag zuerst deine Familie. Kopiert werden nur die Notizen oben und die Interviewanleitung, ohne Fotos, Erinnerungen, Lob, Briefe oder Übersetzungen. Prüfe Namen und Orte vor dem Einfügen bei einem anderen Dienst.|먼저 가족의 동의를 받으세요. 위 기록과 인터뷰 지시문만 복사해요. 사진, 추억, 자랑 한마디, 편지, 번역은 제외해요. 외부 서비스에 붙여넣기 전에 이름과 지역을 확인하세요.
Copy notes and interview instructions|Copiar notas e instrucciones|Copia appunti e istruzioni|Copier notes et consignes|メモと取材の指示をコピー|Copiar notas e instruções|Notizen und Anleitung kopieren|기록과 인터뷰 지시문 복사
Read the full prompt|Ver las instrucciones|Leggi le istruzioni|Voir les consignes|指示の全文を見る|Ver instruções completas|Ganze Anleitung lesen|전체 지시문 보기
Get prompts without previous notes|Instrucciones sin notas anteriores|Istruzioni senza gli appunti|Consignes sans les notes|前回のメモなしで始める|Instruções sem notas anteriores|Anleitung ohne alte Notizen|지난 기록 없이 시작
This is a complete replacement. Missing details are not carried over.|Esta versión sustituye a la anterior. Lo que falte no se copiará.|La nuova versione sostituisce la precedente. I dati mancanti non verranno copiati.|Cette version remplace la précédente. Les éléments absents ne seront pas repris.|全文を更新します。今回記載のない項目は引き継がれません。|Esta versão substitui a anterior. Dados ausentes não serão copiados.|Die neue Version ersetzt die bisherige. Fehlende Angaben werden nicht übernommen.|새 내용으로 전체를 교체해요. 빠진 내용은 이어지지 않아요.
Compare previous|Ver versión anterior|Vedi versione precedente|Voir la version précédente|前の版と比較|Ver versão anterior|Vorige Version ansehen|이전 버전과 비교
What changed since last time?|¿Qué ha cambiado?|Cosa è cambiato?|Quoi de neuf ?|前回との違い|O que mudou?|Was hat sich geändert?|지난번과 달라진 점
Double-check|Revisa este cambio|Ricontrolla|À vérifier|要確認|Confira|Bitte prüfen|다시 확인
Missing this time|Falta esta vez|Manca ora|Absent cette fois|今回は記載なし|Faltou desta vez|Fehlt diesmal|이번에 빠짐
New|Nuevo|Nuovo|Ajout|追加|Novo|Neu|추가
Changed|Modificado|Modificato|Modifié|変更|Alterado|Geändert|변경
Before|Antes|Prima|Avant|前回|Antes|Vorher|이전
Now|Ahora|Ora|Maintenant|今回|Agora|Jetzt|현재
Cook’s credit|Nombre de quien cocina|Chi cucina|Nom en cuisine|料理した人|Quem cozinha|Wer kocht|요리한 분
Festivals or topics|Fiestas o temas|Feste o temi|Fêtes ou thèmes|行事・テーマ|Festas ou temas|Feste oder Themen|명절·주제
Original language|Idioma original|Lingua originale|Langue d’origine|元の言語|Idioma original|Originalsprache|원래 언어
Fill in missing details · optional|Completar datos · opcional|Completa i dati mancanti · facoltativo|Compléter les informations · facultatif|足りない情報を追加・任意|Completar dados · opcional|Fehlende Angaben ergänzen · optional|빠진 정보 추가 · 선택 사항
Add family roots · optional|Añadir raíces familiares · opcional|Aggiungi le origini familiari · facoltativo|Ajouter les origines familiales · facultatif|家族に伝わった地域を追加・任意|Adicionar raízes familiares · opcional|Familiäre Wurzeln ergänzen · optional|가족에게 전해진 지역 추가 · 선택
Family provenance|Raíces familiares|Radici familiari|Origines familiales|家族に伝わった地域|Raízes da família|Familiäre Wurzeln|가족에게 전해진 지역
No first-level region|Sin provincia o estado|Nessuna regione applicabile|Sans région applicable|該当する州・省なし|Sem estado ou província|Keine passende Region|해당 시·도 없음
City|Ciudad|Città|Ville|市区町村|Cidade|Stadt|도시
Ingredients and amounts|Ingredientes y cantidades|Ingredienti e quantità|Ingrédients et quantités|材料と分量|Ingredientes e quantidades|Zutaten und Mengen|재료와 분량
Steps|Pasos|Passaggi|Étapes|手順|Etapas|Schritte|순서
Questions for next time|Para la próxima vez|Da chiedere la prossima volta|À demander la prochaine fois|次回聞くこと|Perguntas para a próxima vez|Fragen fürs nächste Mal|다음에 물어볼 것
Measured|Medido|Misurato|Mesuré|実測|Medido|Gemessen|실측
Yes|Sí|Sì|Oui|はい|Sim|Ja|예
Version changed|La versión cambió|Versione cambiata|La version a changé|版が変わりました|A versão mudou|Version geändert|버전이 바뀌었어요
This preview was already saved.|Ya se guardó esta vista previa.|Questa anteprima è già stata salvata.|Cet aperçu est déjà enregistré.|この内容はすでに保存済みです。|Esta prévia já foi salva.|Diese Vorschau ist bereits gespeichert.|이미 저장된 미리보기예요.
Sharing paused. See Community & appeals for details.|Publicación en pausa. Consulta Comunidad y apelaciones.|Pubblicazione sospesa. Vedi Comunità e ricorsi.|Publication suspendue. Voir Communauté et recours.|公開を保留中です。コミュニティと異議申し立てをご確認ください。|Publicação em pausa. Veja Comunidade e recursos.|Veröffentlichung pausiert. Siehe Community und Einsprüche.|공개가 보류됐어요. 커뮤니티 및 이의 신청에서 확인하세요.
Your photo stays private. The recipe will be shared without it.|La foto sigue privada. Se publicará la receta sin foto.|La foto resta privata. La ricetta verrà pubblicata senza foto.|La photo reste privée. La recette sera publiée sans elle.|写真は非公開のまま、レシピのみ公開します。|A foto continua privada. A receita será publicada sem ela.|Dein Foto bleibt privat. Das Rezept wird ohne Foto veröffentlicht.|사진은 비공개로 두고 레시피만 공개해요.
Photo preview changed or expired. Nothing was published. Please review again.|La vista previa cambió o caducó. No se publicó nada. Revisa de nuevo.|Anteprima cambiata o scaduta. Nulla è stato pubblicato. Ricontrolla.|Aperçu modifié ou expiré. Rien n’a été publié. Vérifiez à nouveau.|写真のプレビューが変更または期限切れになりました。まだ公開していません。もう一度確認してください。|A prévia mudou ou expirou. Nada foi publicado. Confira de novo.|Fotovorschau geändert oder abgelaufen. Nichts veröffentlicht. Bitte erneut prüfen.|사진 미리보기가 바뀌었거나 만료됐어요. 공개되지 않았으니 다시 확인하세요.
""")
)

READING.update(
    labels("""
Sign back in to keep this page|Vuelve a entrar para guardar esta página|Accedi di nuovo per salvare la pagina|Reconnectez-vous pour garder cette page|再ログインして保存|Entre de novo para salvar esta página|Zum Speichern erneut anmelden|다시 로그인해 저장하세요
Your words are still here. Use the same account, then check the page and save again.|Tu texto sigue aquí. Entra con la misma cuenta, revisa y vuelve a guardar.|Il testo è ancora qui. Accedi con lo stesso account, controlla e salva di nuovo.|Votre texte est toujours là. Utilisez le même compte, vérifiez et enregistrez à nouveau.|書いた言葉は残っています。同じアカウントでログインし、確認してもう一度保存してください。|Seu texto continua aqui. Use a mesma conta, confira e salve novamente.|Dein Text ist noch da. Melde dich mit demselben Konto an, prüfe die Seite und speichere erneut.|작성한 글이 남아 있어요. 같은 계정으로 로그인하고 확인한 뒤 다시 저장하세요.
Username|Usuario|Nome utente|Identifiant|ユーザー名|Usuário|Benutzername|사용자 이름
Password|Contraseña|Password|Mot de passe|パスワード|Senha|Passwort|비밀번호
Sign back in|Volver a entrar|Accedi di nuovo|Se reconnecter|再ログイン|Entrar novamente|Erneut anmelden|다시 로그인
Choose a listed province or state.|Elige una provincia o estado de la lista.|Scegli una regione in elenco.|Choisissez une région dans la liste.|一覧から地域を選んでください。|Escolha um estado ou província da lista.|Bitte eine Region aus der Liste wählen.|목록에서 지역을 선택하세요.
Leave links and contact details out of the family name.|No incluyas enlaces ni datos de contacto en el nombre del álbum.|Non inserire link o contatti nel nome dell’album.|Pas de liens ni de coordonnées dans le nom de l’album.|アルバム名にリンクや連絡先を入れないでください。|Não inclua links ou contatos no nome do álbum.|Keine Links oder Kontaktdaten im Albumnamen.|앨범 이름에 링크나 연락처를 넣지 마세요.
Continue later|Continuar más tarde|Continua più tardi|Continuer plus tard|あとで続ける|Continuar mais tarde|Später fortfahren|나중에 계속하기
Download private draft|Descargar borrador privado|Scarica bozza privata|Télécharger le brouillon privé|非公開の下書きを保存|Baixar rascunho privado|Privaten Entwurf herunterladen|비공개 초안 다운로드
Copy draft|Copiar borrador|Copia bozza|Copier le brouillon|下書きをコピー|Copiar rascunho|Entwurf kopieren|초안 복사
This unencrypted file may contain private memories. Save it on your own device and open it under Import & publish next time.|Este archivo sin cifrar puede incluir recuerdos privados. Guárdalo en tu dispositivo y ábrelo en «Importar y publicar» la próxima vez.|Il file non è cifrato e può contenere ricordi privati. Salvalo sul tuo dispositivo e riaprilo in «Importa e pubblica».|Ce fichier non chiffré peut contenir des souvenirs privés. Gardez-le sur votre appareil et ouvrez-le dans « Importer et publier » la prochaine fois.|暗号化されていないファイルに個人的な思い出も含まれます。自分の端末に保存し、次回は「取り込み・公開」から開いてください。|Este arquivo não criptografado pode incluir memórias privadas. Salve-o no seu dispositivo e abra-o em «Importar e publicar» da próxima vez.|Die unverschlüsselte Datei kann private Erinnerungen enthalten. Speichere sie auf deinem eigenen Gerät. Öffne sie später unter „Importieren und veröffentlichen“.|암호화되지 않은 파일에 비공개 추억이 포함됩니다. 본인 기기에만 저장하고 다음에 ‘가져오기 및 공개’에서 여세요.
Preview expired. Paste or upload the reply again.|La vista previa caducó. Pega o sube la respuesta de nuevo.|Anteprima scaduta. Incolla o carica di nuovo la risposta.|Aperçu expiré. Collez ou importez à nouveau la réponse.|プレビューの期限が切れました。回答を再度貼り付けるかアップロードしてください。|A prévia expirou. Cole ou envie a resposta novamente.|Vorschau abgelaufen. Füge die Antwort erneut ein oder lade sie hoch.|미리보기가 만료됐어요. 답변을 다시 붙여넣거나 올려 주세요.
Reselect the photo|Vuelve a elegir la foto|Seleziona di nuovo la foto|Resélectionnez la photo|写真を選び直してください|Selecione a foto novamente|Foto erneut wählen|사진을 다시 선택하세요
Our family memories|Recuerdos de familia|Ricordi di famiglia|Souvenirs de famille|家族の思い出|Memórias de família|Familienerinnerungen|우리 가족의 추억
Notes and photos stay private until you share them individually.|Las notas y fotos son privadas. Tú eliges cuáles compartir.|Testi e foto restano privati. Scegli tu cosa condividere.|Chaque texte et photo reste privé tant que vous ne le partagez pas.|文章も写真も最初は非公開。公開するものは一つずつ選べます。|Textos e fotos ficam privados. Você escolhe quais compartilhar.|Texte und Fotos bleiben privat. Du entscheidest für jeden Eintrag, was du teilst.|글과 사진은 비공개로 저장돼요. 하나씩 골라 공유하세요.
＋ Add a note or photos|＋ Añadir texto o fotos|＋ Aggiungi una nota o foto|＋ Ajouter un mot ou des photos|＋ 文章や写真を追加|＋ Adicionar texto ou fotos|＋ Notiz oder Fotos hinzufügen|＋ 글이나 사진 추가
A moment to remember|Un recuerdo|Un ricordo|Un souvenir|残したい思い出|Uma lembrança|Eine Erinnerung|기억하고 싶은 순간
Even one thing someone said at dinner…|Hasta una frase de la cena…|Anche solo una frase detta a tavola…|Même une phrase entendue à table…|食卓でのひと言だけでも…|Até uma frase dita à mesa…|Auch ein einzelner Satz beim Essen …|밥상에서 나눈 한마디도 좋아요…
Choose photos|Elegir fotos|Scegli foto|Choisir des photos|写真を選ぶ|Escolher fotos|Fotos wählen|사진 선택
Choose up to 10 photos, 10 MB total|Hasta 10 fotos, 10 MB en total|Fino a 10 foto, 10 MB in tutto|10 photos maximum, 10 Mo au total|写真は10枚、合計10 MBまで|Até 10 fotos, 10 MB no total|Bis zu 10 Fotos, insgesamt 10 MB|사진 최대 10장, 총 10 MB
Measurement photos · show below ingredients if shared|Fotos de medidas · al publicarlas aparecen bajo los ingredientes|Foto delle misure · se pubblicate appaiono sotto gli ingredienti|Photos des mesures · sous les ingrédients si publiées|分量の写真 · 公開すると材料の下に表示|Fotos das medidas · se publicadas, aparecem sob os ingredientes|Mengenfotos · nach Freigabe unter den Zutaten|계량 사진 · 공개하면 재료 아래에 표시
I have permission to save any photos.|Tengo permiso para guardar estas fotos.|Ho il permesso di salvare queste foto.|J’ai l’autorisation d’enregistrer ces photos.|写真の保存について許可を得ています。|Tenho permissão para salvar estas fotos.|Ich darf diese Fotos speichern.|사진 저장에 동의를 받았어요.
Save privately|Guardar en privado|Salva in privato|Enregistrer en privé|非公開で保存|Salvar em privado|Privat speichern|비공개로 저장
Bring back just the memories|Importar solo recuerdos|Importa solo i ricordi|Importer seulement les souvenirs|思い出だけ取り込む|Importar só as memórias|Nur Erinnerungen importieren|추억만 가져오기
Use the interview prompts with your AI. Ask to focus on memories. Dictate a story and check any edits, then paste “Organize recipe” into the same chat. Your recipe and pride line stay unchanged.|Pide a tu IA una entrevista sobre recuerdos. Dicta la historia y revisa los cambios. Pega la instrucción para organizar la receta en el mismo chat. La receta y tu frase de orgullo no cambian.|Usa le istruzioni per l’intervista con la tua IA e chiedi di parlare dei ricordi. Racconta la storia, verifica le modifiche e incolla le istruzioni per organizzare la ricetta nella stessa chat. La ricetta e la tua frase di orgoglio restano intatte.|Demandez à votre IA de centrer l’entretien sur les souvenirs. Dictez votre récit, vérifiez les retouches et collez la consigne de mise en forme de la recette dans la même discussion. La recette et votre mot de fierté restent intacts.|いつものAIにインタビューの指示を貼り、思い出を中心に聞いてもらいましょう。話を整理した内容を確認したら、同じ会話にレシピ整理の指示を貼ります。レシピと自慢のひと言は変わりません。|Peça à sua IA uma entrevista sobre lembranças. Conte a história, confira as edições e cole a instrução para organizar a receita na mesma conversa. A receita e sua frase de orgulho ficam intactas.|Gib deiner KI die Interviewanleitung und bitte sie, nach Erinnerungen zu fragen. Erzähle deine Geschichte, prüfe die Änderungen und füge die Anleitung zum Ordnen des Rezepts im selben Chat ein. Rezept und stolzer Spruch bleiben unverändert.|쓰던 AI에 인터뷰 지침을 붙여 넣고 추억을 중심으로 물어봐 달라고 하세요. 이야기를 들려주고 정리한 내용을 확인한 다음 같은 대화에 레시피 정리 지침을 붙여 넣으세요. 레시피와 자랑 한마디는 바뀌지 않아요.
Get interview prompts|Ver instrucciones|Istruzioni per l’intervista|Consignes d’entretien|インタビューの指示を開く|Instruções da entrevista|Interviewanleitung öffnen|인터뷰 지침 보기
Or choose a document|O elige un documento|Oppure scegli un documento|Ou choisir un document|またはファイルを選択|Ou escolha um documento|Oder Datei auswählen|또는 문서 선택
Save only memories privately|Guardar solo recuerdos en privado|Salva solo i ricordi in privato|Enregistrer seulement les souvenirs en privé|思い出だけ非公開で保存|Salvar só as memórias em privado|Nur Erinnerungen privat speichern|추억만 비공개로 저장
Current cover|Portada actual|Copertina attuale|Couverture actuelle|この版の表紙|Capa atual|Aktuelles Titelbild|현재 표지
Public ↗|Público ↗|Pubblico ↗|Public ↗|公開中 ↗|Público ↗|Öffentlich ↗|공개 중 ↗
Make private|Pasar a privado|Rendi privato|Rendre privé|非公開に戻す|Tornar privado|Privat stellen|비공개로 전환
Private|Privado|Privato|Privé|非公開|Privado|Privat|비공개
Preview before sharing|Ver antes de publicar|Anteprima prima di pubblicare|Aperçu avant publication|公開前に確認|Ver antes de publicar|Vorschau vor dem Teilen|공개 전 미리 보기
Edit note|Editar texto|Modifica nota|Modifier la note|文章を編集|Editar texto|Notiz bearbeiten|글 수정
Family photo|Foto familiar|Foto di famiglia|Photo de famille|家族写真|Foto de família|Familienfoto|가족사진
What others will see|Lo que verán los demás|Cosa vedranno gli altri|Ce que les autres verront|ほかの人に見える内容|O que os outros vão ver|Das sehen andere|다른 사람에게 보이는 내용
Anyone with the link can see this item. It also appears on public versions of this recipe. Withdrawing the recipe leaves this link active. Saved copies cannot be recalled.|Quien tenga el enlace podrá verlo. También aparecerá en las versiones públicas de la receta. Retirar la receta no desactiva el enlace. No se pueden retirar las copias guardadas.|Chi ha il link può vedere questo contenuto. Appare anche nelle versioni pubbliche della ricetta. Se ritiri la ricetta il link resta attivo. Non puoi ritirare le copie salvate.|Toute personne disposant du lien pourra voir cet élément. Il figurera aussi dans les versions publiques de la recette. Le retrait de la recette ne désactive pas ce lien. Les copies enregistrées ne peuvent pas être retirées.|リンクを知っている人は誰でも閲覧できます。公開中のレシピにも表示されます。レシピを非公開にしてもリンクは有効です。保存済みのコピーは回収できません。|Quem tiver o link poderá ver este item. Ele também aparecerá nas versões públicas da receita. Retirar a receita não desativa o link. Não é possível recolher cópias salvas.|Alle mit dem Link können diesen Eintrag sehen. Er erscheint auch in öffentlichen Versionen des Rezepts. Der Link bleibt aktiv, wenn du das Rezept zurückziehst. Gespeicherte Kopien lassen sich nicht zurückholen.|링크를 가진 누구나 볼 수 있고 공개된 레시피에도 표시돼요. 레시피 공개를 취소해도 이 링크는 유효해요. 이미 저장된 사본은 회수할 수 없어요.
I checked the content and everyone involved agrees to share it publicly.|He revisado el contenido y todas las personas implicadas aceptan su publicación.|Ho verificato il contenuto e tutte le persone coinvolte acconsentono alla pubblicazione.|J’ai vérifié le contenu et toutes les personnes concernées acceptent sa publication.|内容を確認し、関係者全員から公開の同意を得ました。|Conferi o conteúdo e todas as pessoas envolvidas concordam com a publicação.|Ich habe den Inhalt geprüft und alle Beteiligten stimmen der Veröffentlichung zu.|내용을 확인했고 관련된 모든 분이 공개에 동의했어요.
Publish just this one|Publicar solo esto|Pubblica solo questo|Publier uniquement cet élément|この一件だけ公開|Publicar só este item|Nur diesen Eintrag veröffentlichen|이 항목만 공개
Keep private|Mantener en privado|Mantieni privato|Garder privé|非公開のままにする|Manter privado|Privat lassen|비공개 유지
Delete…|Eliminar…|Elimina…|Supprimer…|削除…|Excluir…|Löschen…|삭제…
Delete this photo?|¿Eliminar esta foto?|Eliminare questa foto?|Supprimer cette photo ?|この写真を削除しますか？|Excluir esta foto?|Dieses Foto löschen?|이 사진을 삭제할까요?
Delete this memory?|¿Eliminar este recuerdo?|Eliminare questo ricordo?|Supprimer ce souvenir ?|この思い出を削除しますか？|Excluir esta lembrança?|Diese Erinnerung löschen?|이 추억을 삭제할까요?
This photo will be removed from every version that uses it as a cover. The recipe stays.|Se quitará de todas las versiones que la usan como portada. Se conserva la receta.|Verrà rimossa da tutte le versioni che la usano come copertina. La ricetta rimane.|Elle sera retirée de toutes les versions qui l’utilisent en couverture. La recette restera.|この写真を表紙に使っているすべての版から写真が消えます。レシピは残ります。|A foto será removida de todas as versões que a usam como capa. A receita fica.|Das Foto verschwindet aus allen Versionen, die es als Titelbild nutzen. Das Rezept bleibt.|이 사진을 표지로 쓰는 모든 버전에서 사진이 사라져요. 레시피는 그대로 남아요.
Translations of this memory will also be deleted.|También se eliminarán las traducciones de este recuerdo.|Verranno eliminate anche le traduzioni di questo ricordo.|Les traductions de ce souvenir seront aussi supprimées.|この思い出の翻訳も削除されます。|As traduções desta lembrança também serão excluídas.|Auch die Übersetzungen dieser Erinnerung werden gelöscht.|이 추억의 번역도 함께 삭제돼요.
This can’t be undone. Copies others have saved cannot be recalled.|No se puede deshacer ni retirar las copias que otras personas hayan guardado.|Non puoi annullare l’operazione o ritirare le copie salvate da altri.|Cette action est irréversible. Les copies enregistrées par d’autres ne peuvent pas être retirées.|削除は取り消せません。ほかの人が保存したコピーは回収できません。|Esta ação é irreversível. Não é possível recolher cópias salvas por outras pessoas.|Das lässt sich nicht rückgängig machen. Kopien, die andere gespeichert haben, bleiben erhalten.|삭제하면 복구할 수 없어요. 다른 사람이 저장한 사본은 회수할 수 없어요.
Keep in album|Conservar en el álbum|Tieni nell’album|Garder dans l’album|アルバムに残す|Manter no álbum|Im Album behalten|앨범에 남기기
Confirm deletion|Confirmar eliminación|Conferma eliminazione|Confirmer la suppression|削除する|Confirmar exclusão|Löschen bestätigen|삭제 확인
This entry changed. Check the album again.|Este contenido ha cambiado. Vuelve a revisar el álbum.|La voce è cambiata. Ricontrolla l’album.|Cet élément a changé. Vérifiez à nouveau l’album.|内容が変わりました。アルバムでもう一度確認してください。|Este item mudou. Confira o álbum novamente.|Der Eintrag hat sich geändert. Prüfe das Album erneut.|내용이 바뀌었어요. 앨범을 다시 확인해 주세요.
Remove photo|Quitar foto|Rimuovi foto|Retirer la photo|写真を外す|Remover foto|Foto entfernen|사진 제외
Select the photos to keep again.|Vuelve a elegir las fotos que quieras conservar.|Seleziona di nuovo le foto da tenere.|Resélectionnez les photos à garder.|残したい写真を選び直してください。|Selecione de novo as fotos que quer manter.|Wähle die gewünschten Fotos erneut aus.|남길 사진을 다시 선택하세요.
Clear selection|Quitar selección|Annulla selezione|Effacer la sélection|選択を解除|Limpar seleção|Auswahl aufheben|선택 해제
Photo preview|Vista previa de la foto|Anteprima foto|Aperçu de la photo|写真のプレビュー|Prévia da foto|Fotovorschau|사진 미리보기
Enable JavaScript or use JPEG, PNG or a WebP up to 8 MP.|Activa JavaScript o usa JPEG, PNG o WebP de hasta 8 MP.|Attiva JavaScript o usa JPEG, PNG o WebP fino a 8 MP.|Activez JavaScript ou utilisez un JPEG, un PNG ou un WebP de 8 Mpx maximum.|JavaScriptを有効にするか、JPEG、PNG、または800万画素以内のWebPを選んでください。|Ative o JavaScript ou use JPEG, PNG ou WebP de até 8 MP.|Aktiviere JavaScript oder verwende JPEG, PNG oder WebP bis 8 MP.|자바스크립트를 켜거나 JPEG, PNG 또는 800만 화소 이하의 WebP를 선택하세요.
Choose JPG, PNG or WebP up to 10 MB and 25 MP.|Elige JPG, PNG o WebP de hasta 10 MB y 25 MP.|Scegli JPG, PNG o WebP fino a 10 MB e 25 MP.|Choisissez un JPG, PNG ou WebP de 10 Mo et 25 Mpx maximum.|10 MB・2500万画素以内のJPG、PNG、WebPを選んでください。|Escolha JPG, PNG ou WebP de até 10 MB e 25 MP.|Wähle JPG, PNG oder WebP mit max. 10 MB und 25 MP.|10 MB, 2,500만 화소 이하의 JPG, PNG 또는 WebP를 선택하세요.
Check your photo and family’s permission before saving.|Comprueba la foto y el permiso familiar antes de guardar.|Controlla foto e consenso della famiglia prima di salvare.|Vérifiez la photo et l’accord familial avant de sauvegarder.|保存前に写真と家族の同意を確認してください。|Confira a foto e a autorização da família antes de salvar.|Prüfe Foto und Zustimmung der Familie vor dem Speichern.|저장 전에 사진과 가족의 동의를 확인하세요.
Making the cover. You can save the photo now.|Creando portada. Ya puedes guardar la foto.|Copertina in corso. Puoi già salvare la foto.|Couverture en cours. Vous pouvez déjà enregistrer la photo.|表紙を作成中です。今すぐ写真を保存することもできます。|Criando a capa. Você já pode salvar a foto.|Titelbild wird erstellt. Du kannst das Foto schon speichern.|표지 제작 중이에요. 사진은 지금 저장해도 돼요.
""")
)

# Sent only with the private save form, in the selected language.
SAVE_MESSAGES = labels("""
Unreadable photo or over 25 MP|Foto ilegible o de más de 25 MP|Foto illeggibile o oltre 25 MP|Photo illisible ou de plus de 25 Mpx|写真が開けないか、2500万画素を超えています|Foto ilegível ou acima de 25 MP|Foto unlesbar oder über 25 MP|사진을 열 수 없거나 2,500만 화소를 초과해요
Could not save this photo. Retry or remove it.|No se guardó la foto. Reintenta o quítala.|Foto non salvata. Riprova o rimuovila.|Photo non enregistrée. Réessayez ou retirez-la.|写真を保存できませんでした。再試行するか写真を外してください。|Foto não salva. Tente de novo ou remova a foto.|Foto nicht gespeichert. Erneut versuchen oder Foto entfernen.|사진을 저장하지 못했어요. 다시 시도하거나 사진을 빼 주세요.
Please sign in again.|Vuelve a entrar.|Accedi di nuovo.|Reconnectez-vous.|再ログインしてください。|Entre novamente.|Bitte erneut anmelden.|다시 로그인하세요.
Save not confirmed. Stay here and save again. Your recipe won’t be duplicated.|Sin confirmación. Quédate aquí y guarda de nuevo. No se duplicará la receta.|Salvataggio non confermato. Resta qui e salva di nuovo. Non ci saranno duplicati.|Enregistrement non confirmé. Restez ici et réessayez. La recette ne sera pas dupliquée.|保存を確認できません。このページでもう一度保存してください。重複しません。|Sem confirmação. Fique aqui e salve de novo. A receita não será duplicada.|Speicherung unbestätigt. Bleib hier und speichere erneut. Das Rezept wird nicht doppelt angelegt.|저장이 확인되지 않았어요. 여기서 다시 저장하세요. 레시피가 중복되지 않아요.
Too many attempts. Try again later.|Demasiados intentos. Inténtalo más tarde.|Troppi tentativi. Riprova più tardi.|Trop de tentatives. Réessayez plus tard.|試行回数が多すぎます。しばらくしてから再試行してください。|Muitas tentativas. Tente mais tarde.|Zu viele Versuche. Bitte später erneut versuchen.|시도가 너무 많아요. 잠시 후 다시 시도하세요.
Signed in. Please check and save again.|Sesión iniciada. Revisa y guarda de nuevo.|Accesso riuscito. Controlla e salva di nuovo.|Connexion réussie. Vérifiez et enregistrez à nouveau.|ログインしました。確認してもう一度保存してください。|Você entrou. Confira e salve novamente.|Angemeldet. Bitte prüfen und erneut speichern.|로그인했어요. 확인 후 다시 저장하세요.
Preview expired. Please import again.|Vista previa caducada. Vuelve a importar.|Anteprima scaduta. Importa di nuovo.|Aperçu expiré. Réimportez la réponse.|期限切れです。もう一度取り込んでください。|Prévia expirada. Importe novamente.|Vorschau abgelaufen. Bitte erneut importieren.|미리보기가 만료됐어요. 다시 가져오세요.
Another album is open. Sign out of that account first.|Hay otro álbum abierto. Cierra primero esa sesión.|È aperto un altro album. Esci prima da quell’account.|Un autre album est ouvert. Déconnectez-vous d’abord de ce compte.|別のアルバムが開いています。先にログアウトしてください。|Outro álbum está aberto. Saia dessa conta primeiro.|Ein anderes Album ist offen. Melde dich dort zuerst ab.|다른 앨범이 열려 있어요. 해당 계정에서 먼저 로그아웃하세요.
Check the original username and password.|Comprueba el usuario y la contraseña originales.|Controlla nome utente e password originali.|Vérifiez l’identifiant et le mot de passe du compte initial.|元のユーザー名とパスワードを確認してください。|Confira o usuário e a senha originais.|Prüfe Benutzername und Passwort des ursprünglichen Kontos.|기존 계정 이름과 비밀번호를 확인하세요.
Could not confirm sign-in. Try again.|No se confirmó el acceso. Reintenta.|Accesso non confermato. Riprova.|Connexion non confirmée. Réessayez.|ログインを確認できません。再試行してください。|Login não confirmado. Tente novamente.|Anmeldung nicht bestätigt. Bitte erneut versuchen.|로그인이 확인되지 않았어요. 다시 시도하세요.
Saving privately…|Guardando en privado…|Salvataggio privato…|Enregistrement privé…|非公開で保存中…|Salvando em privado…|Privat speichern…|비공개로 저장 중…
Please wait and save again.|Espera y vuelve a guardar.|Attendi e salva di nuovo.|Patientez puis enregistrez à nouveau.|しばらくしてから再度保存してください。|Aguarde e salve novamente.|Bitte warten und erneut speichern.|잠시 후 다시 저장하세요.
Already saved or updated. Your latest changes haven’t overwritten it.|Ya se guardó o actualizó. Tus últimos cambios no sobrescribieron la versión guardada.|Già salvata o aggiornata. Le ultime modifiche non hanno sovrascritto la versione salvata.|Déjà enregistrée ou mise à jour. Vos modifications n’ont pas écrasé la version enregistrée.|保存済み、または新版があります。今回の変更で上書きしていません。|Já foi salva ou atualizada. As últimas alterações não substituíram a versão salva.|Bereits gespeichert oder aktualisiert. Deine letzten Änderungen haben nichts überschrieben.|이미 저장되었거나 새 버전이 있어요. 이번 수정으로 덮어쓰지 않았어요.
Open saved version|Abrir versión guardada|Apri versione salvata|Ouvrir la version enregistrée|保存済みの版を見る|Abrir versão salva|Gespeicherte Version öffnen|저장된 버전 열기
Preview expired. Copy your words and import the reply again.|Vista previa caducada. Copia lo que escribiste y vuelve a importar la respuesta.|Anteprima scaduta. Copia il tuo testo e importa di nuovo la risposta.|Aperçu expiré. Copiez votre texte puis réimportez la réponse.|期限切れです。書いた言葉をコピーしてから回答を再度取り込んでください。|Prévia expirada. Copie seu texto e importe a resposta de novo.|Vorschau abgelaufen. Kopiere deinen Text und importiere die Antwort erneut.|미리보기가 만료됐어요. 직접 쓴 글을 복사한 뒤 답변을 다시 가져오세요.
Confirm photo permission first.|Confirma primero el permiso para la foto.|Prima conferma il consenso per la foto.|Confirmez d’abord l’autorisation pour la photo.|先に写真の許可を確認してください。|Confirme primeiro a autorização da foto.|Bitte zuerst die Fotoerlaubnis bestätigen.|먼저 사진 사용 동의를 확인하세요.
Up to 10 photos, 10 MB total.|Hasta 10 fotos y 10 MB en total.|Fino a 10 foto e 10 MB totali.|10 photos, 10 Mo au total maximum.|写真は10枚、合計10 MBまでです。|Até 10 fotos e 10 MB no total.|Bis zu 10 Fotos, insgesamt 10 MB.|사진 최대 10장, 총 10 MB까지예요.
Preparing photos|Preparando fotos|Preparazione foto|Préparation des photos|写真を準備中|Preparando fotos|Fotos vorbereiten|사진 준비 중
""")

READING.update(
    labels("""
Public location · “I made it” defaults to your family location|Lugar público · «¡Me salió!» usa por defecto el de tu familia|Luogo pubblico · «Ce l’ho fatta!» usa di base quello della famiglia|Lieu public · « J’ai réussi ! » utilise par défaut le lieu de votre famille|公開地域・「できました！」では家族の地域が初期値です|Local público · “Consegui!” usa por padrão o local da família|Öffentlicher Ort · Bei „Es ist gelungen!“ gilt standardmäßig der Familienort|공개 지역 · ‘성공했어요’ 선택 시 기본값은 가족의 지역이에요
Public under your family name. Omit addresses.|Se publica a nombre de tu familia. No incluyas direcciones.|Pubblicata a nome della famiglia. Non inserire indirizzi.|Publié au nom de votre famille. N’indiquez pas d’adresse.|家族名で公開されます。住所は書かないでください。|Publicado em nome da família. Não inclua endereços.|Öffentlich im Namen deiner Familie. Bitte keine Adressen angeben.|가족 이름으로 공개돼요. 상세 주소는 쓰지 마세요.
Choose a country or territory|Elige un país o territorio|Scegli un Paese o territorio|Choisissez un pays ou territoire|国・地域を選んでください|Escolha um país ou território|Land oder Gebiet auswählen|국가나 지역을 선택하세요
Your reply refers to a different version. The ingredients may be in a different order.|Tu respuesta se refiere a otra versión. El orden de los ingredientes puede ser distinto.|La risposta si riferisce a un’altra versione. Gli ingredienti potrebbero essere in un ordine diverso.|La réponse concerne une autre version. L’ordre des ingrédients peut être différent.|この記録は別の版のものです。材料の順番が違う場合があります。|A resposta se refere a outra versão. A ordem dos ingredientes pode ser diferente.|Die Antwort bezieht sich auf eine andere Version. Die Reihenfolge der Zutaten kann abweichen.|다른 버전의 기록이에요. 재료 순서가 다를 수 있어요.
Preview on the original version|Ver con la versión original|Anteprima sulla versione originale|Aperçu sur la version d’origine|元の版でプレビュー|Prévia na versão original|Vorschau mit der ursprünglichen Version|원래 버전에서 미리보기
This reply doesn’t match. Open the recipe link you cooked from and paste the full reply.|La respuesta no coincide. Abre el enlace de la receta que usaste y pega la respuesta completa.|La risposta non corrisponde. Apri il link della ricetta che hai seguito e incolla la risposta completa.|La réponse ne correspond pas. Ouvrez le lien de la recette suivie et collez toute la réponse.|この版と一致しません。調理時に使ったレシピのリンクを開き、回答を丸ごと貼り付けてください。|A resposta não corresponde. Abra o link da receita que usou e cole a resposta completa.|Die Antwort passt nicht. Öffne den Rezeptlink, mit dem du gekocht hast, und füge die ganze Antwort ein.|기록이 맞지 않아요. 요리할 때 사용한 레시피 링크를 열고 답변 전체를 붙여넣으세요.
Paste one complete reply or upload a text file up to 500 KB.|Pega la respuesta completa o sube un archivo de texto de hasta 500 KB.|Incolla la risposta completa o carica un file di testo fino a 500 KB.|Collez la réponse complète ou importez un fichier texte de 500 Ko maximum.|回答をすべて貼り付けるか、500 KB以内のテキストファイルを選んでください。|Cole a resposta completa ou envie um arquivo de texto de até 500 KB.|Füge eine vollständige Antwort ein oder lade eine Textdatei bis 500 KB hoch.|답변 전체를 붙여넣거나 500 KB 이하 텍스트 파일을 올려 주세요.
Check the ingredient changes.|Revisa los cambios de ingredientes.|Controlla le modifiche agli ingredienti.|Vérifiez les changements d’ingrédients.|材料の変更点を確認してください。|Confira as alterações nos ingredientes.|Prüfe die Änderungen bei den Zutaten.|재료 변경 사항을 확인하세요.
Confirm the replacement or removal yourself.|Confirma la sustitución o eliminación.|Conferma la sostituzione o la rimozione.|Confirmez vous-même le remplacement ou le retrait.|置き換えや取り除いた材料をご自身で確認してください。|Confirme a substituição ou remoção.|Bestätige selbst, was du ersetzt oder weggelassen hast.|재료를 바꾸거나 뺐는지 직접 확인하세요.
Use each original row only once.|Usa cada fila original una sola vez.|Usa ogni riga originale una sola volta.|Utilisez chaque ligne d’origine une seule fois.|元の材料は各行1回だけ指定してください。|Use cada linha original só uma vez.|Jede Originalzeile nur einmal verwenden.|원래 재료의 각 행은 한 번만 사용하세요.
Choose a recreation or attempt for practice details.|Elige si lo preparaste o fue un intento.|Indica se hai rifatto il piatto o se era una prova.|Précisez si vous avez réussi le plat ou fait un essai.|調理メモには完成または試作の記録を選んでください。|Indique se fez o prato ou se foi uma tentativa.|Gib für Kochnotizen an, ob es geklappt hat oder ein Versuch war.|조리 메모는 완성 또는 시도 기록을 선택하세요.
""")
)

# Each option explains the deferred switch in the language the reader picked.
LANGUAGE_NEXT = {
    "zh-hans": "填写内容还在，下一页将使用中文。",
    "en": "Your entries are still here. The next page will be in English.",
    "es": "Tus datos siguen aquí. La próxima página estará en español.",
    "it": "Il testo è ancora qui. La prossima pagina sarà in italiano.",
    "fr": "Votre saisie reste ici. La prochaine page sera en français.",
    "ja": "入力内容はそのままです。次のページから日本語になります。",
    "pt": "Seu texto continua aqui. A próxima página estará em português.",
    "de": "Deine Eingaben bleiben hier. Die nächste Seite ist auf Deutsch.",
    "ko": "작성한 내용은 그대로예요. 다음 페이지부터 한국어로 표시돼요.",
}

READING.update(
    labels("""
Couldn’t switch languages. Your entries are still here.|No se pudo cambiar el idioma. Tus datos siguen aquí.|Cambio di lingua non riuscito. Il testo è ancora qui.|Changement de langue impossible. Votre saisie reste ici.|言語を変更できませんでした。入力内容はそのままです。|Não foi possível mudar o idioma. Seu texto continua aqui.|Sprachwechsel fehlgeschlagen. Deine Eingaben bleiben hier.|언어를 바꾸지 못했어요. 작성한 내용은 그대로예요.
""")
)

READING.update(
    labels("""
Shorten your search.|Acorta la búsqueda.|Abbrevia la ricerca.|Raccourcissez la recherche.|検索語を短くしてください。|Encurte a pesquisa.|Kürze den Suchtext.|검색어를 줄여 주세요.
Try fewer keywords.|Usa menos palabras.|Usa meno parole.|Essayez moins de mots.|検索語を減らしてください。|Use menos palavras.|Verwende weniger Suchbegriffe.|검색어 수를 줄여 주세요.
This topic is unavailable. Try a dish name.|Tema no disponible. Busca un plato.|Tema non disponibile. Cerca un piatto.|Thème indisponible. Cherchez un plat.|この特集は利用できません。料理名で検索してください。|Tema indisponível. Pesquise um prato.|Thema nicht verfügbar. Suche nach einem Gericht.|주제를 찾을 수 없어요. 요리 이름으로 검색해 보세요.
Add cooking details|Añadir detalles de preparación|Aggiungi dettagli sulla preparazione|Préciser la préparation|調理の詳細を追加|Adicionar detalhes do preparo|Zubereitung ergänzen|조리 정보 추가
Save|Guardar|Salva|Enregistrer|保存|Salvar|Speichern|저장
Cooking details|Detalles de preparación|Dettagli della preparazione|Détails de la préparation|調理の記録|Detalhes do preparo|Details zur Zubereitung|조리 기록
Private sign-in details|Acceso privado|Credenziali private|Identifiants privés|非公開のログイン情報|Dados privados de acesso|Private Anmeldedaten|비공개 로그인 정보
Public album details|Datos públicos del álbum|Dati pubblici dell’album|Informations publiques de l’album|アルバムの公開情報|Dados públicos do álbum|Öffentliche Albumdaten|앨범 공개 정보
Our submissions|Nuestras publicaciones|I nostri contributi|Nos contributions|わが家の投稿|Nossas publicações|Unsere Beiträge|우리 가족의 게시물
Blocked families|Familias bloqueadas|Famiglie bloccate|Familles bloquées|ブロックした家族|Famílias bloqueadas|Blockierte Familien|차단한 가족
Recipe|Receta|Ricetta|Recette|レシピ|Receita|Rezept|레시피
Family memory|Recuerdo familiar|Ricordo di famiglia|Souvenir de famille|家族の思い出|Memória de família|Familienerinnerung|가족의 추억
Cooking letter|Carta de cocina|Lettera dalla cucina|Lettre de cuisine|台所からの便り|Carta da cozinha|Küchenbrief|요리 편지
Thank-you card|Tarjeta de agradecimiento|Biglietto di ringraziamento|Carte de remerciement|感謝のカード|Cartão de agradecimento|Dankeskarte|감사 카드
Submission|Publicación|Contributo|Publication|投稿|Publicação|Beitrag|게시물
Sharing paused|Publicación en pausa|Pubblicazione sospesa|Publication suspendue|公開保留中|Publicação suspensa|Veröffentlichung pausiert|공개 보류 중
Appeal received|Apelación recibida|Ricorso ricevuto|Recours reçu|異議申し立て受付済み|Recurso recebido|Einspruch eingegangen|이의 신청 접수됨
Priority review|Revisión prioritaria|Revisione prioritaria|Examen prioritaire|優先審査|Revisão prioritária|Vorrangige Prüfung|우선 검토
Reported|Denunciado|Segnalato|Signalé|通報あり|Denunciado|Gemeldet|신고됨
Changed or deleted|Modificado o eliminado|Modificato o eliminato|Modifié ou supprimé|変更または削除済み|Alterado ou excluído|Geändert oder gelöscht|변경 또는 삭제됨
Review queue|Pendiente de revisión|Da esaminare|En attente d’examen|審査待ち|Aguardando revisão|Zur Prüfung|검토 대기
Our family inbox|Buzón familiar|Posta di famiglia|Boîte familiale|家族の受信箱|Caixa de entrada da família|Familienpostfach|가족 우편함
Family correspondence|Correspondencia familiar|Corrispondenza tra famiglie|Courrier entre familles|家族間のやりとり|Correspondência entre famílias|Familienbriefwechsel|가족 간 편지
Request correspondence|Solicitar correspondencia privada|Chiedi di scriversi in privato|Demander à échanger en privé|手紙のやりとりを申し込む|Solicitar correspondência privada|Privaten Briefwechsel anfragen|비공개 편지 신청
You can write privately once the family accepts. They see only your public family name, this dish and the selected reason. Keep contact details out of your family name.|Podrás escribir en privado cuando la familia acepte. Solo verá el nombre público de tu familia, este plato y el motivo elegido. No incluyas datos de contacto en el nombre.|Potrai scrivere in privato dopo il consenso della famiglia. Vedrà solo il nome pubblico della tua famiglia, il piatto e il motivo scelto. Non inserire recapiti nel nome.|Une fois la demande acceptée, vous pourrez écrire en privé. La famille ne verra que votre nom de famille public, ce plat et le motif choisi. Évitez les coordonnées dans le nom.|相手の同意後に手紙を書けます。申請では公開中の家族名、この料理、選んだ理由だけが相手に表示されます。家族名に連絡先を入れないでください。|Você poderá escrever em privado quando a família aceitar. Ela verá apenas o nome público da sua família, este prato e o motivo escolhido. Não inclua contatos no nome.|Nach Zustimmung könnt ihr euch privat schreiben. Die Familie sieht nur euren öffentlichen Familiennamen, das Gericht und den gewählten Grund. Lasst Kontaktdaten im Namen weg.|상대 가족이 동의하면 비공개 편지를 쓸 수 있어요. 신청 시 공개 가족 이름, 이 요리, 선택한 이유만 보여요. 가족 이름에 연락처를 넣지 마세요.
""")
)
