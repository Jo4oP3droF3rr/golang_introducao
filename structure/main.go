package main

import "fmt"


type eletricEngine struct {
	kpkwh uint8
	kwp uint8
}

type gasEngine struct {
	kpg     uint8 //default = 0
	gallons uint8 //default = 0
	dono
	int
}

type dono struct {
	nome string
}

//Tenho mais de 1 tipo de Motor porem tenho funcoes similares que poderiam ser aplicadas para os dois, nesse caso vou usar uma interface
//criando uma funcao para acessar quanta energia ainda resta
func (e eletricEngine) kilometerLeft() uint8{
	return e.kpkwh * e.kwp
}

//criando uma funcao para acessar quantos litros de gasolina ainda restam
func (e gasEngine) kilometersLeft() uint8 { // no "(e gasEngine)" nós atrelamos a função ao tipo gasEngine
	return e.kpg * e.gallons
}

//interface
type engine interface{
	kilometersLeft() uint8
}

//Tenho mais de 1 tipo de Motor porem tenho funcoes similares que poderiam ser aplicadas para os dois, nesse caso vou usar uma interface
func podeChegarLa(e engine, kilometrosRestantes uint8) {
	if e.kilometersLeft() >= kilometrosRestantes {
		fmt.Print("Vai conseguir chegar la")
	} else {
		fmt.Print("Não vai conseguir chegar la")
	}
}

func main() {
	var myEngine gasEngine = gasEngine{kpg: 25, gallons: 15, dono: dono{"Joao"}, int: 10} //ou gasEngine{25,15,dono{"Joao"}, 10} ou declarar posteriormente "myEngine.gallons = 15"
	fmt.Println(myEngine.kpg, myEngine.gallons, myEngine.nome)

	//tambem pode-se criar estuturas dentro do codigo

	var myEngine2 = struct {
		kpg     uint8
		gallons uint8
	}{25, 15}

	fmt.Println(myEngine2.kpg, myEngine2.gallons)
	fmt.Printf("Quilometros restantes: %v\n", myEngine.kilometersLeft()) //output: 119
	podeChegarLa(myEngine, 100)

}
