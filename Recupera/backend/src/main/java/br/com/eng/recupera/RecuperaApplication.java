package br.com.eng.recupera;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

import java.util.TimeZone;

@SpringBootApplication
@ConfigurationPropertiesScan
public class RecuperaApplication {
    public static void main(String[] args) {
        // Datas e horas da Vivo chegam sem fuso: o mesmo fuso em qualquer maquina deixa o resultado igual.
        TimeZone.setDefault(TimeZone.getTimeZone("America/Sao_Paulo"));
        SpringApplication.run(RecuperaApplication.class, args);
    }
}
