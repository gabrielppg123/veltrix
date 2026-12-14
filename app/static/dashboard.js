'use strict';
const botao = document.getElementById('importar');
const feedback = document.getElementById('feedback');
function informar(mensagem, erro = false) {
    feedback.hidden = false;
    feedback.textContent = mensagem;
    feedback.classList.toggle('erro', erro);
}
async function aguardar(id) {
    for (let i = 0; i < 30; i++) {
        const resposta = await fetch('/processamentos/' + encodeURIComponent(id), {cache: 'no-store'});
        if (!resposta.ok) throw new Error('Não foi possível consultar o processamento. Atualize a página.');
        const dados = await resposta.json();
        if (dados.estado === 'concluido') {
            informar('Importação concluída. Atualize o dashboard para ver o resultado.');
            return;
        }
        if (['falhou', 'publicacao_incerta'].includes(dados.estado)) throw new Error('Processamento requer atenção. Consulte o dashboard.');
        informar('Importação aceita. Estado: ' + dados.estado + '.');
        await new Promise(resolve => setTimeout(resolve, 1500));
    }
    informar('Importação aceita e ainda em processamento. Atualize mais tarde.');
}
if (botao) botao.addEventListener('click', async () => {
    botao.disabled = true;
    informar('Consultando a Credora…');
    try {
        const resposta = await fetch('/integracoes/credora/recebiveis', {method: 'POST', headers: {'Accept': 'application/json'}});
        if (!resposta.ok) {
            if (resposta.status === 502) throw new Error('Credora indisponível ou autenticação inválida. Verifique a integração local.');
            if (resposta.status === 503) throw new Error('Publicação não confirmada. Consulte os registros antes de repetir.');
            throw new Error('Não foi possível importar. HTTP ' + resposta.status + '.');
        }
        const dados = await resposta.json();
        await aguardar(dados.id);
    } catch (erro) {
        informar(erro.message || 'Falha de comunicação.', true);
    } finally {
        botao.disabled = false;
    }
});
