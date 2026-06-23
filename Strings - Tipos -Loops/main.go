package main

import (
	"errors"
	"fmt"
	"unicode/utf8" //serve pra conseguir usar função que le o tamanho da string, pois o len, le a quantidade de bytes que ocupa nao a quantidade de caracteres.
	"strings" //usando stringbuilder
)


func main(){
	var intNum int
	fmt.Print(intNum)
	fmt.Print("\n")
	fmt.Print(utf8.RuneCountInString("teste")) //Rune é um tipo de dado em Go
	fmt.Print("\n")
	fmt.Print(len("Y"))
	fmt.Print("\n")
	fmt.Println("\n\n=====FUNÇÕES=====\n\n")
	printMe()
	fmt.Print("\n")
	var numerator int = 10
	var denominator int = 2
	var result, rest, err  = divisaoInteira(numerator, denominator)
	if err!= nil{
		fmt.Print("Erro encontrado pois o valor padrão dos erros foi alterado!")
	} else if rest == 0{
		fmt.Printf("Resto: %v", rest)
	}else{
		fmt.Printf("Resultado: %v \nResto: %v", result, rest) // %v para mostrar os valores e ordenar eles de acordo apos a frase, 1 e 2 String
	}

	switch{
		//break é aplicado automaticamente
		case err != nil:
			fmt.Println("Erro encontrado pois o valor padrão dos erros foi alterado!")
		case rest == 0:
			fmt.Printf("\nResto: %v\n", rest)
		default:
			fmt.Printf("Resultado: %v \nResto: %v\n", result, rest)
	}

	switch result {
	case 0:
		fmt.Println("\nA divisao foi exata")
	case 1,2:
		fmt.Println("A divisao quase foi exata")
	default:
		fmt.Println("A divisao ficou em aberto")
	}
	

	//arrays
	fmt.Println("\n\n=====ARRAYS=====\n")
	var intArr [3] int32 // ou var intArr [3]int32 = [3]int32{1,2,3} ou intArr := [...]int32{1,2,3} <- nesse caso ele sabe que o array pode apenas ter 3 elementos por causa do [...]
	intArr[1] = 12
	fmt.Println(intArr[0])
	fmt.Println(intArr[1:3])

	//Slices, basicamente arrays sem comprimento
	
	fmt.Println("\n\n=====SLICES=====\n")
	var intSlice []int32 = []int32{4,5,6}
	fmt.Println(intSlice)
	fmt.Printf("Quantidade de elementos do array: %v\nCapacidade do array: %v\n", len(intSlice), cap(intSlice))
	intSlice= append(intSlice,7) // o append funciona colocando os valores anteriores e adicionando o novo, o compilador vai verificar se a capacidade suporta o elemento, se não, ele vai criar um novo com uma capacidade maior, lembrete existem duas funções, cap e len, len ve quantos elementos tem e cap a capacidade que pode ser diferente
	fmt.Println(intSlice)
	fmt.Printf("Quantidade de elementos do array: %v\nCapacidade do array: %v\n", len(intSlice), cap(intSlice))

	//adicionando mais elementos entre Slices

	var intSlice2 []int32 = []int32{8,9}
	intSlice = append(intSlice, intSlice2...) //tem que ter os 3 pontos

	//podemos usar a função make na hora de criar um slice make(tipo, quantidade de elemntos, capacidade)
	var intSlice3 []int32 = make([]int32, 3 ,8)
	fmt.Println(intSlice3)

	fmt.Println("\n\n=====MAPS=====\n")

	var myMap map[string]uint8 = make(map[string]uint8)
	fmt.Println(myMap)
	var myMap2 = map[string]uint8{"Joao":19, "Milena":18}
	fmt.Println(myMap2["Joao"])
	//CUIDADO, o map sempre retorna algo mesmo que não existe, quando for pegar algum valor ele retorna dois, onde o segundo é oum boolean se existe dentro do map ou não então quando for criar uma variavel use, var nome, ok =myMap2["Joao"]
	var idade, ok =myMap2["Joao"]
	if ok {
		fmt.Printf("%v anos de idade!\n",idade)
	}else{
		fmt.Printf("O nome citado não Existe!\n")
	}

	//LOOPS

	for name, age := range myMap2{
		fmt.Printf("Nome %v \nIdade: %v", name,age) // Não tem ordem! pode vim "1. João 2. Milena" na 1 vez e "1. Milena 2. Joao" na 2 vez
	}

	for i, v := range intArr{ // i e o index e v o valor
		fmt.Printf("Index: %v, Value: %v", i , v)
	}

	//"while loops" tecnicamente

	var i int = 0
	for i<10{
		fmt.Println(i)
		i = i + 1
	}

	// ou

	for{
		if i>10{
			break
		}
		i = i + 1
	}

	//ou

	for i := 0; i<10 ; i++{
		fmt.Print(i)
	}
	//deletando valor
	delete(myMap2, "Joao")

	//strings
	fmt.Println("\n\n=====STRINGS=====\n")

	var myString string = "résumé"
	var indexed = myString[1] // retorna a posição do caracter dentro da String
	fmt.Printf("%v, %T", indexed, indexed) //valor e tipo, o tipo retorna o valor em bytes da string, o caracter "é" em bytes utf-8 é representado por[11000011][10101001], porém o %T apenas coleta o primeiro byte que é 195, mas vera que no loop em que usamos len ele pega o valor inteiro. 
	for i,v := range myString{
		fmt.Println(i,v) // como dito anteriormente sobre como "é" é representado em bytes UTF-8 pode-se observar que ele pula o index 2, pois "é" são 2 bytes.
	}
	fmt.Printf("tamanho da string: %v", len(myString)) //retorna 8 apesar de ter apenas 6 letras, pois cada "é" representa 2 bytes, ou seja a função len retorna quantidade de bytes e não caracteres dentro de uma string

	//caso eu queira que mostre exatamente o numero correto do caracter, podemos usar rune, que é um unicode
	var myString2 = []rune("résumé") // pode declarar tambem usando var myString2 = 'résumé'
	var indexed2 = myString2[1]
	fmt.Printf("\n%v, %T", indexed2, indexed2)
	for i,v := range myString2{
		fmt.Println(i,v) // como dito anteriormente sobre como "é" é representado em bytes UTF-8 pode-se observar que ele pula o index 2.
	}

	//concatenação

	var strSlice = []string{"o", "l", "á", " ", "m", "u", "n","d","o"}
	var catString = ""
	for i := range strSlice{
		catString += strSlice[i]
	}
	fmt.Printf("\n%v", catString)
	
	var strBuilder strings.Builder
	for i := range strSlice{
		strBuilder.WriteString(strSlice[i])
	}
	catString = strBuilder.String()
	fmt.Printf("\nUsando String Builder: %v", catString)

	}  

//funcoes

func printMe(){
	fmt.Print("Olaa")
}

func divisaoInteira (Numerador int, Denominador int) (int,int, error){
	var err error //valor default é nil
	if Denominador == 0{
		err = errors.New("Não pode dividir por zero")
		return 0,0, err
	}
	Divisao := Numerador / Denominador
	Resto := Numerador % Denominador
	return Divisao, Resto, err
}