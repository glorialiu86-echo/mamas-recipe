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
