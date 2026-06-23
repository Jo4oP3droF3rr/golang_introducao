package main

import (
	"fmt"
	"math/rand"
	"sync"
	"time"
)

var m = sync.RWMutex{}
var dbData = []string{"id1", "id2", "id3", "id4"}
var wg = sync.WaitGroup{}
var results = []string{}

func main() {
	t0 := time.Now()
	for i := 0; i < len(dbData); i++ {
		wg.Add(1)
		go dbCall(i)
	}
	wg.Wait()
	fmt.Printf("\nTotal execution time: %v", time.Since(t0))
	fmt.Printf("\n Os resultados são %v\n", results)

	fmt.Println("\n====Channels junto com Go Routines====\n")
	var c = make(chan int) //esse cannel so pode conter um unico valor int
	go process(c)          //atribuindo 1 para o channel, quando atribui o codigo para aqui ate algo ler o valor
	fmt.Print(<-c)
}

func dbCall(i int) {
	var delay float32 = rand.Float32() * 2000
	time.Sleep(time.Duration(delay) * time.Millisecond)
	save(dbData[i])
	log()
	wg.Done()
}

func save(result string) {
	m.Lock() //quando é usado ele trava a gravação na memória até terminar de gravar o valor determinado, o problema disso é que ele trava todas as outras go routines de serem gravadas
	results = append(results, result)
	m.Unlock() //libera a gravação no espaço de memóoria dessa forma não sendo possíel sobrescrever com várias ações acontecendo simuntaneamente
}

func log() {
	m.RLock()
	fmt.Printf("\nO resultado do banco de dados é: %v", results)
	m.RUnlock()
}

//channels + go routines

func process(c chan int) {
	defer close(c) //fechamos o channel para informar que terminados de incrementar
	for i:=0;i<=5; i++{
		c <- i
	} 
}
