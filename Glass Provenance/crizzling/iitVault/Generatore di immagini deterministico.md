Le serie temporali fake saranno create con diversi tipi di algoritmo. 

Gli algoritmi di generazione delle immagini saranno deterministici e le immagini verranno create in modo euristico basandosi sull’aspetto grafico finale delle immagini generate. 

Queste serie temporali fake servono per verificare se l’algoritmo riesce a fare predizioni corrette. 

Se riesce a fare le predizioni a prescindere dall’ algoritmo utilizzato, con una buona probabilità riuscirà a fare predizioni anche sulle serie temporali reali, che seguono un algoritmo sconosciuto.

- individuazione di una serie di campioni circolari sfumati tratti da immagini reali
- Scatter random di questi campioni  fino al completamento dell’immagine
- Valutazione dei migliori risultati per il perfezionamento dell’algoritmo
	- umana 
	- Eventuale [[Algoritmo di classificazione fake vs reale]] per 



Cerco di automatizzare quello che farei  a mano simulando una degradazione reale

  

definizioni:

campione = un'immagine con i bordi che sfumano lentamente verso il trasparente. I bordi sfumati  servono per sovrapporla ad immagini già esistenti senza che si veda il bordo

crizzlingSamples = un array di campioni estratti da alcune immagini degradate, interessate da crizzling ma non crepate

simpleCrackSamples =  un array di campioni estratti da alcune immagini degradate, interessate da crizzling ma con una crepa

complexCrackSamples =  un array di campioni estratti da alcune immagini degradate, interessate da crizzling e con diverse crepe  

crackThreshold = numero di crizzingSamples necessari prima di avere il primo crack 

  

ora creiamo una serie:

frame [0]=  un'immagine reale poco degradata
frame [1]=  frame [0]  
frame [2]=  frame [0]  
..

frame [j]= aggiungo in un punto casuale un crizzlingSample pescato casualmente
frame [j+1]=  frame [j]  
frame [j+2]=  frame [j]  
...

frame [k] = aggiungo altro un punto casuale un crizzlingSample pescato casualmente
frame [k+1]=  frame [k]  
frame [k+2]=  frame [k]
...

ripeti aggiungendo crizzlingSamples per crackThreshold volte
..

frame [n]= aggiungo in un punto casuale un  crackSample  pescato casualmente
frame [n+1]=  frame [n]  
frame [n+2]=  frame [n]  
...

frame [k] = aggiungo altro un punto casuale un  crackSample   pescato casualmente
frame [k+1]=  frame [k]  
frame [k+2]=  frame [k]
...

etc...

[[Prevedere le fratture di un materiale usando informazioni strutturali]]
