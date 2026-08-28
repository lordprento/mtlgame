#include "HackableInterface.h"

bool IHackableInterface::CanBeHacked_Implementation(APawn* InstigatorPawn) const
{
	return InstigatorPawn != nullptr;
}

float IHackableInterface::GetHackDuration_Implementation() const
{
	return 1.5f;
}

void IHackableInterface::StartHack_Implementation(APawn* InstigatorPawn)
{
	(void)InstigatorPawn;
}

void IHackableInterface::AbortHack_Implementation(APawn* InstigatorPawn)
{
	(void)InstigatorPawn;
}

void IHackableInterface::CompleteHack_Implementation(APawn* InstigatorPawn)
{
	(void)InstigatorPawn;
}
