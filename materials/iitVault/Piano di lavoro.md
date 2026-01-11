[[Prevedere le fratture di un materiale usando informazioni strutturali]]
[[training generico o specifico 1]]

1. **obiettivo1**: distinguere il grado di deterioramento di un vetro usando una CNN . A questo scopo servirà:

	1. creare un dataset con immagini reali deteriorate e non deteriorate,  
	2.  Con questo dataset istruire una CNN,  per esempio PyTorch, che classifichi le nuove immagini che arrivano. 
	3. valutare i risultati ottenuti
	4. Se non funziona, ripartire con un dataset di maggiori dimensioni
	5. Se funziona, all'interno di ognuna di queste categorie, suddividere ogni categoria del dataset in altre due categorie 
	6. Usare la CNN usando come dataset ognuna di queste due categorie, ottenendo così quattro categorie,
	7. ripetere dal punto 3, suddividendo in due le categorie del dataset finchè l'occhio umano riesce a percepirne la differenza. 
	   
	   In questo modo si possono creare una serie di categorie che rappresentano un valore discreto del grado di deterioramento.  

2. **obiettivo2**: fare delle previsioni su cosa succederà ad una serie temporale di immagini nel futuro. Questo ragionamento, ha ancora molte incognite però ci proviamo:

	1. creare delle serie temporali fake, cioè delle sequenze di immagini, dei video stop-motion in cui avviene il deterioramento, usando semplicemente software di photo editing
	2. capito il meccanismo, creare un algoritmo deterministico che, campionando alcune parte di immagini reali e distribuendole in una immagine di partenza esistente, generi automaticamente dei video, aggiungendo via via deterioramenti e crepe.
	3. usare i video così ottenuti per addestrare un algoritmo che cerchi di prevedere i fotogrammi successivi.
	4.  valutare i risultati, se non funziona aumentare il dataset.
	5. creare algoritmi di generazione con logiche diverse, per aumentare il dataset e diversificare i metodi di creazione dei deterioramenti e delle crepe
	6. usare i video così ottenuti per addestrare ulteriormente l'algoritmo, con l'obiettivo di rendere il dataset indipendente dal modo in cui questi video sono stati creati
	7. valutare i risultati, se funziona, vista l'indipendenza dall'algoritmo di generazione di crepe e imperfezioni, è probabile che funzioni anche con serie temporali reali.


- Preparazione 
	- [[Setup acquisizione immagini ]]
- Degradation Index
	-  per valori discreti [[Classificazione degradation state usando AI]] 
	- per valori continui [[Regressione AI ]] 

- Creazione di serie temporali di immagini [Glass Degradation Dataset ](https://gitlab.com/adolfoweb/glass-degradation-dataset.git)
	- con immagini reali [[Acquisizione dataset con serie temporali reali]]
	- con Immagini fake [[Algoritmo di generazione vetri fake]]

- Algoritmo di [[Change detection]] 
	- deterministico (da approfondire)
	- AI. Usare come dataset le serie temporali con immagini fake per verificare se le predizioni sono attendibili. Poi usare il dataset reale. [video predictions paper](https://arxiv.org/pdf/2004.05214.pdf)


