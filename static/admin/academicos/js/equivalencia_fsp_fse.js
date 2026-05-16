document.addEventListener('DOMContentLoaded', function() {
    // Configurar los pares de campos equivalentes
    const paresCampos = [
        ['id_eneroFSP', 'id_eneroFSE'],
        ['id_febreroFSP', 'id_febreroFSE'],
        ['id_marzoFSP', 'id_marzoFSE'],
        ['id_abrilFSP', 'id_abrilFSE'],
        ['id_mayoFSP', 'id_mayoFSE'],
        ['id_junioFSP', 'id_junioFSE'],
        ['id_julioFSP', 'id_julioFSE'],
        ['id_agostoFSP', 'id_agostoFSE'],
        ['id_septiembreFSP', 'id_septiembreFSE'],
        ['id_octubreFSP', 'id_octubreFSE'],
        ['id_noviembreFSP', 'id_noviembreFSE'],
        ['id_diciembreFSP', 'id_diciembreFSE']
    ];

    paresCampos.forEach(function(par) {
        const campoFSP = document.getElementById(par[0]);
        const campoFSE = document.getElementById(par[1]);
        
        if (campoFSP && campoFSE) {
            // Cuando cambia FSP, actualizar FSE
            campoFSP.addEventListener('input', function() {
                campoFSE.value = this.value;
            });
            
            // Cuando cambia FSE, actualizar FSP
            campoFSE.addEventListener('input', function() {
                campoFSP.value = this.value;
            });
        }
    });
});