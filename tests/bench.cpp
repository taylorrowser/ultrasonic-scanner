#include <cassert>
#include <cstdint>
#include <algorithm>
using byte=uint8_t;
#define ISR(x) void x()
int PINB,PCMSK0,PCICR,INPUT,OUTPUT,LOW=0,HIGH=1;
uint32_t t=500;
uint32_t micros(){return 0;}
uint32_t millis(){return t;}
struct {void begin(int){} int read(){return 0;} bool available(){return false;} template<class T> void print(T){} template<class T> void println(T){} }Serial;
int pins[12];
void digitalWrite(int p,int v){pins[p]=v;}
void pinMode(int,int){}
void delayMicroseconds(int){}
int pulseIn(int,int,int){return 580;}
void interrupts(){}
void noInterrupts(){}
int constrain(int v,int a,int b){return std::min(b,std::max(a,v));}
#include "../Scanner/Scanner.ino"
uint32_t u=0;
void tap(byte c){

edge(u+=50000);edge(u+=13500);
uint32_t bits=0xff00UL|(uint32_t(c)<<16)|(uint32_t(byte(~c))<<24);
for(int i=0;i<32;i++)edge(u+=(bits>>i&1)?2250:1125);
assert(availableKey);t+=300;command('?');loop();
}
int main(){
setup();command('?');command('K');
for(int i=1;i<=5;i++)tap(i);
assert(!armed&&learned==5);
tap(1);assert(target==0);
command('A');tap(1);assert(target==-6);
for(int i=0;i<10;i++){t+=25;loop();}
assert(pos==-6);
// A new press then a short repeat moves twice.
tap(2);
for(int i=0;i<10;i++){t+=10;loop();}
edge(u+=40000);edge(u+=11250);loop();
assert(target==6);
for(int i=0;i<10;i++){t+=10;loop();}
tap(3);assert(homed&&pos==-limit);
command('L');assert(target==-limit);tap(4);
edge(u+=40000);edge(u+=11250);loop();
assert(sweep);
bool reached=false;
for(int i=0;i<180;i++){command('?');t+=25;loop();assert(abs(pos)<=limit);reached|=pos==limit;}
assert(reached);tap(4);assert(!sweep);command('P');tap(5);assert(!sweep);
for(int k=0;k<6;k++){
assert(limit==bounds[k]);
command('P');
command('+');assert(stage==k);
bool left=false,right=false;
for(int i=0;i<4*limit+5;i++){
command('?');t+=10;loop();
assert(abs(pos)<=limit);
left|=pos==-limit;right|=pos==limit;
}
assert(left&&right);
command('S');command('+');
}
assert(stage==5);
command('P');command('Z');assert(!sweep&&!homed&&!armed&&stage==0);
command('A');command('V');assert(polarity==-1);
command('H');assert(pos==-28);
command('P');t+=2000;loop();assert(!armed&&!homed&&!online&&!sweep);
for(int i=2;i<=5;i++)assert(!pins[i]);
}
