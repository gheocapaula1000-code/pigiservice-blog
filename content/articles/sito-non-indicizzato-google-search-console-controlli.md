---
slug: sito-non-indicizzato-google-search-console-controlli
title: "Sito non indicizzato su Google: 7 controlli pratici"
seo_title: "Sito non indicizzato su Google: 7 controlli pratici (2027)"
description: "Il tuo sito o blog non appare su Google? Ecco i 7 controlli ufficiali da fare in Google Search Console tra sitemap, robots.txt, canonical e URL."
niche: pmi-ristoranti
date: 2026-12-23
updated: 2027-01-02
read_time: 8 min
tags: Google Search Console, Indicizzazione Google, Sitemap, SEO tecnica
cta_title: Vuoi un blog già impostato per l'indicizzazione su Google?
cta_text: Realizziamo e gestiamo il blog per il tuo sito con struttura pulita, sitemap aggiornata, dati strutturati e guide chiare pronte per Google.
cta_url: /servizio-blog/
cta_label: Scopri il servizio blog per il tuo sito
---

Hai messo online il tuo sito aziendale o pubblicato nuovi articoli sul blog, ma cercandoli su Google non compare nulla — oppure in Google Search Console vedi la sitemap scaricata con decine di URL inviati e **0 pagine indicizzate**. È una situazione molto comune, soprattutto per siti nuovi, statici o appena migrati, e nella maggior parte dei casi dipende da pochi fattori tecnici verificabili in autonomia.

In questa guida vediamo i **7 controlli pratici** basati sulla documentazione ufficiale di Google Search Central per capire perché una pagina non è ancora indicizzata e come intervenire senza andare a tentoni.

## Prima verifica: la pagina è davvero assente da Google?

Prima di cambiare impostazioni sul sito, verifica lo stato reale. Nella [Guida al Report Indicizzazione delle pagine di Search Console](https://support.google.com/webmasters/answer/7440203?hl=it), Google suggerisce per i siti di piccole dimensioni (sotto le 500 pagine) di verificare prima se le pagine chiave risultano già presenti tramite una ricerca `site:tuodominio.it` su Google e poi usare il report di Search Console per approfondire eventuali blocchi.

Attenzione a un punto importante: `site:` è solo una verifica orientativa. Lo strumento ufficiale e preciso per sapere esattamente cosa vede Google di un singolo indirizzo è il **Controllo URL** dentro Google Search Console.

## I 7 controlli pratici con Google Search Console

### 1. Controlla che la proprietà in Search Console sia verificata (e copra il sottodominio giusto)
Se gestisci sia `tuosito.it` sia `blog.tuosito.it`, ricorda che una proprietà "Prefisso URL" registrata solo su `https://tuosito.it/` **non** mostra i dati del sottodominio `blog.tuosito.it`. Per monitorare tutto insieme conviene verificare una proprietà di tipo **Dominio** (tramite record DNS TXT) oppure verificare separatamente anche il sottodominio con il meta tag HTML nel `<head>` e cliccare su *Verifica* dentro Search Console.

### 2. Verifica lo stato della pagina con lo strumento "Controllo URL"
Incolla l'indirizzo completo della pagina nella barra in alto di Search Console. Troverai una delle situazioni più comuni:

| Stato in Search Console | Significato pratico | Azione consigliata |
| --- | --- | --- |
| **L'URL non è su Google** (nessun errore tecnico) | Google non lo ha ancora scansionato o è in coda | Clicca su *Richiedi indicizzazione* per gli URL prioritari |
| **Rilevata, ma attualmente non indicizzata** | Google conosce l'URL ma non l'ha ancora scansionato | Migliora i link interni, verifica la velocità e attendi la coda di scansione |
| **Scansionata, ma attualmente non indicizzata** | Google ha letto la pagina ma ha deciso di non indicizzarla ora | Arricchisci il contenuto, verifica che non sia duplicato o troppo scarno |
| **Esclusa dal tag `noindex`** | La pagina contiene un'istruzione che vieta l'indicizzazione | Rimuovi il meta tag `noindex` o l'header HTTP `X-Robots-Tag: noindex` |

### 3. Controlla il file `robots.txt`
Apri `https://tuodominio.it/robots.txt` dal browser. Come spiegato nella documentazione ufficiale [Introduzione ai file robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro?hl=it), il file `robots.txt` indica ai crawler a quali URL possono accedere. Se per errore contiene `Disallow: /` (succede spesso quando un sito passa dall'ambiente di sviluppo alla produzione), Googlebot non può scansionare alcuna pagina.

Verifica anche che `robots.txt` indichi correttamente il percorso della tua sitemap (es. `Sitemap: https://tuodominio.it/sitemap.xml`).

### 4. Verifica assenza di `noindex` e codici di stato HTTP corretti
Un errore frequente sui CMS (come WordPress) è lasciare attiva l'opzione *"Scoraggia i motori di ricerca dall'effettuare l'indicizzazione di questo sito"*, che inserisce `<meta name="robots" content="noindex">` in tutte le pagine.

Usa la funzione *Testa URL pubblicato* dentro lo strumento Controllo URL di Search Console: ti mostra in pochi secondi se la pagina risponde con codice **200 OK** e se è autorizzata all'indicizzazione.

### 5. Controlla i tag `rel="canonical"`
Se hai pagine accessibili sia con `www` sia senza `www`, oppure con e senza slash finale `/`, Google potrebbe considerarle duplicati. Secondo la guida ufficiale [Come specificare un URL canonico con rel="canonical"](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls?hl=it), ogni pagina deve dichiarare un URL canonico coerente (e preferibilmente allineato agli URL presenti nella sitemap). Un `canonical` sbagliato che punta a un'altra pagina impedisce l'indicizzazione dell'URL corretto.

### 6. Invia (o reinvia) la `sitemap.xml` pulita
La sitemap aiuta Google a scoprire in modo efficiente tutte le pagine importanti del sito. Come ricorda la guida [Informazioni sulle Sitemap di Google Search Central](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview?hl=it), inserire una sitemap pulita — che contenga solo URL canonici, accessibili (HTTP 200) e non bloccati — facilita la scansione soprattutto su siti nuovi o con pochi link esterni in ingresso.

### 7. Rafforza i link interni e rispetta i tempi tecnici di Google
Una pagina "orfana" (senza link che puntano a lei dalla homepage, dal menu o da altri articoli) viene scoperta e rivalutata molto più lentamente. Collega sempre le pagine importanti dal menu principale e dagli articoli correlati (per esempio, per chi ha anche un'attività fisica locale, collegare sito e scheda locale come spiegato nella nostra [checklist per Google Business Profile](/articoli/gbp-checklist-google-maps/) e curare i tempi di caricamento come nella guida su [Google PageSpeed per smartphone](/articoli/sito-lento-smartphone-google-pagespeed/)).

Infine, nella guida ufficiale [Chiedere a Google una nuova scansione di URL](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl?hl=it), Google precisa che la scansione può richiedere **da alcuni giorni ad alcune settimane** e che inviare più volte la stessa richiesta non accelera il processo.

## Checklist rapida di controllo (da salvare)

- Proprietà verificata in Google Search Console (dominio o prefisso esatto del sottodominio).
- `robots.txt` accessibile e senza `Disallow: /` involontari.
- Nessun tag `noindex` sulle pagine pubbliche.
- Codice HTTP `200 OK` verificato con *Testa URL pubblicato*.
- Tag `rel="canonical"` coerente con l'URL della pagina e con la `sitemap.xml`.
- `sitemap.xml` inviata in Search Console senza errori di lettura.
- Link interni attivi dalla homepage, dal menu e da almeno 1–2 contenuti correlati.

## Non vuoi gestire sitemap, Search Console e pubblicazioni da solo?

Tenere in ordine struttura tecnica, sitemap, velocità mobile e pubblicazione regolare di nuovi articoli richiede metodo e continuità. Se vuoi affiancare al tuo sito aziendale o al tuo e-commerce un blog già curato nei dettagli tecnici ed editoriali, puoi vedere come lavoriamo nella pagina del [servizio blog per siti aziendali ed e-commerce](/servizio-blog/).

## Domande frequenti

### Perché la mia sitemap mostra "URL inviati" ma "0 indicizzati"?
Su un sito nuovo o appena collegato a Search Console è normale che Google scarichi prima la sitemap e metta gli URL in coda di scansione. Se dopo alcune settimane il numero resta fermo a zero, usa *Controllo URL* su 2–3 pagine chiave per verificare se compaiono blocchi (`noindex`, `robots.txt`, `canonical` errato) oppure lo stato *"Scansionata, ma attualmente non indicizzata"*.

### Richiedere l'indicizzazione più volte accelera Google?
No. La documentazione ufficiale di Google Search Central chiarisce che inviare richieste ripetute per lo stesso URL non velocizza la scansione e che esistono quote giornaliere sullo strumento Controllo URL. Per tanti URL insieme il metodo consigliato è inviare una `sitemap.xml` aggiornata.

### Se una pagina è indicizzata appare automaticamente in prima pagina?
No. Indicizzazione significa che Google ha inserito la pagina nel proprio archivio e può mostrarla nei risultati. La posizione dipende invece dalla pertinenza rispetto alla ricerca, dalla qualità e utilità del contenuto, dalla struttura del sito e dalla concorrenza nel settore.

## Fonti ufficiali verificate
- Google Search Console Help — [Report Indicizzazione delle pagine](https://support.google.com/webmasters/answer/7440203?hl=it)
- Google Search Central — [Chiedere a Google una nuova scansione di URL](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl?hl=it)
- Google Search Central — [Informazioni sulle Sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview?hl=it)
- Google Search Central — [Introduzione ai file robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro?hl=it)
- Google Search Central — [Come specificare un URL canonico con rel="canonical"](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls?hl=it)
