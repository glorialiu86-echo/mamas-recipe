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
Wait a bit, Mum.|Mamá, más despacio.|Mamma, aspetta.|Attends, maman.|お母さん、待って。|Mãe, devagar.|Warte kurz, Mama.|엄마, 잠깐만.
Let me write it down.|Quiero apuntarlo.|Voglio scriverlo.|Je veux noter ta recette.|書き留めたいんだ。|Quero anotar.|Ich schreib’s mir auf.|나도 적어 둘게.
I may never make it quite like you do. But if I write down how you do it, a family halfway around the world might taste a little of my childhood.|Quizá nunca me salga como a ti. Pero si lo apunto, otra familia al otro lado del mundo podrá probar un poquito de mi infancia.|Forse non mi riuscirà mai come a te. Ma se lo scrivo, una famiglia dall’altra parte del mondo potrà assaggiare un po’ della mia infanzia.|Je ne saurai peut-être jamais le faire comme toi. Si je le note, une famille à l’autre bout du monde pourra goûter un peu de mon enfance.|同じ味にはできないかもしれない。でも、書き残しておけば、遠い国の食卓に私の子どもの頃の味が届くかもしれない。|Talvez eu nunca faça igual a você. Mas se eu anotar, uma família do outro lado do mundo poderá provar um pedacinho da minha infância.|Vielleicht gelingt es mir nie so wie dir. Aber wenn ich es aufschreibe, kann eine Familie am anderen Ende der Welt ein Stück meiner Kindheit schmecken.|엄마처럼 만들진 못해도, 적어 두면 지구 반대편의 누군가도 내 어린 시절의 맛을 볼 수 있을 거야.
Save a family recipe|Guardar una receta|Salva una ricetta|Garder une recette|家の味を残す|Guardar uma receita|Rezept festhalten|우리 집 요리 기록
What should I ask?|¿Qué le pregunto?|Cosa chiedo?|Que demander ?|何を聞けばいい？|O que perguntar?|Was soll ich fragen?|뭘 물어볼까?
Dinner’s ready!|¡A comer!|A tavola!|À table !|ごはんだよ！|À mesa!|Essen ist fertig!|밥 먹자!
A space for the first family photo.|Un lugar para la primera foto familiar.|Qui ci sarà la prima foto di famiglia.|Une place pour la première photo de famille.|最初の家族写真はここに。|Espaço para a primeira foto de família.|Platz fürs erste Familienfoto.|첫 가족사진을 위한 자리.
No styling needed. Catch the moment someone brings the dish to the table.|No hace falta posar. Basta con ese instante en que el plato llega a la mesa.|Basta una foto di chi porta il piatto in tavola.|Pas besoin de poser. Saisissez l’instant où le plat arrive à table.|料理を食卓に運ぶ瞬間を、そのまま撮ってみよう。|Basta registrar o momento em que o prato chega à mesa.|Fotografiere einfach den Moment, in dem das Essen auf den Tisch kommt.|요리를 식탁에 올리는 순간을 담아 보세요.
Save a private page →|Guardar en privado →|Salva in privato →|Garder en privé →|非公開で保存 →|Guardar em privado →|Privat speichern →|비공개로 저장 →
""")
