function cardLink(){
 if(location.hash!=='#nfc')return false
 history.replaceState(history.state,'',location.pathname+location.search)
 return true
}
module.exports = cardLink
