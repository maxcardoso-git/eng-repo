package br.com.eng.recupera.indicador.f1;

import br.com.eng.recupera.filtro.FiltroParams;
import br.com.eng.recupera.indicador.IndicadorResposta;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import org.springframework.util.MultiValueMap;

/** GET /api/f1/indicadores/{codigo}?safra=2025&cluster=... Um case por indicador; os nao implementados respondem 501. */
@RestController
@RequestMapping("/api/f1/indicadores")
public class F1IndicadorController {
    private final F1Ind01OrdensSemContato ind01;
    private final F1Ind02ContatosAntesDaVisita ind02;
    private final F1Ind03AgendamentoPorJornada ind03;
    private final F1Ind04TempoAtePrimeiroContato ind04;
    private final F1Ind05AgendadaContraSurpresa ind05;
    private final F1Ind06AgendaveisSemAgendamento ind06;
    private final F1Ind07RetencaoPorCanal ind07;

    public F1IndicadorController(F1Ind01OrdensSemContato ind01, F1Ind02ContatosAntesDaVisita ind02, F1Ind03AgendamentoPorJornada ind03,
                                 F1Ind04TempoAtePrimeiroContato ind04, F1Ind05AgendadaContraSurpresa ind05,
                                 F1Ind06AgendaveisSemAgendamento ind06, F1Ind07RetencaoPorCanal ind07) {
        this.ind01 = ind01; this.ind02 = ind02; this.ind03 = ind03; this.ind04 = ind04; this.ind05 = ind05; this.ind06 = ind06;
        this.ind07 = ind07;
    }

    @GetMapping("/{codigo}")
    public IndicadorResposta indicador(@PathVariable String codigo, @RequestParam MultiValueMap<String, String> q) {
        FiltroParams filtros = FiltroParams.de(q);
        return switch (codigo) {
            case "01" -> ind01.calcular(filtros);
            case "02" -> ind02.calcular(filtros);
            case "03" -> ind03.calcular(filtros);
            case "04" -> ind04.calcular(filtros);
            case "05" -> ind05.calcular(filtros);
            case "06" -> ind06.calcular(filtros);
            case "07" -> ind07.calcular(filtros);
            default -> throw new ResponseStatusException(HttpStatus.NOT_IMPLEMENTED,
                    "Indicador F1-" + codigo + " ainda nao implementado. Ver docs/04-indicadores.md e docs/07-backlog.md");
        };
    }
}
